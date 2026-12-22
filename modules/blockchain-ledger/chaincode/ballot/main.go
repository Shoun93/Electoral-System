// Chaincode ghi kết quả phân loại phiếu lên sổ cái Hyperledger Fabric.
// CHƯA KIỂM THỬ: cần chạy trên mạng Fabric thật (xem network/deploy.sh). Chỉ đã kiểm tra cú pháp (gofmt)
// và go test với stub giả trong CI.
package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"strconv"
	"strings"
	"time"

	"ballot/merkle"

	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

const (
	mspCommission    = "Org1MSP"       // Org1: ban tổ chức bầu cử, đăng ký mô hình
	mspCountingBoard = "Org2MSP"       // Org2: tổ kiểm phiếu, ghi kết quả + đóng lô
	mspSupervisor    = "Org3MSP"       // Org3: giám sát, khóa expected set + xác minh
	privateColl      = "BallotPrivate" // collection riêng, xem collections.json

	roleCountingOfficer = "counting_officer" // thuộc tính (attribute) định danh Fabric CA, không phải MSP
	roleSupervisor      = "supervisor"

	saltSize     = 32 // byte ngẫu nhiên do client sinh, bảo vệ commit khỏi bị dò ngược
	pseudoIDSize = 16 // byte -> 32 ký tự hex, thay cho tên file làm định danh công khai của phiếu

	setOpen       = "OPEN"
	setLocked     = "LOCKED"
	setSuperseded = "SUPERSEDED"
)

// BallotCommitRecord: PUBLIC. Chỉ chứa cam kết, không chứa pred/conf/imageSha256/ballotID gốc.
type BallotCommitRecord struct {
	Commit   string `json:"commit"`
	Recorder string `json:"recorder"`
}

// BallotPrivateRecord: PRIVATE (collection BallotPrivate). Bản ghi đầy đủ của một phiếu.
type BallotPrivateRecord struct {
	PseudoID    string `json:"pseudoId"`
	Pred        string `json:"pred"`
	Conf        string `json:"conf"` // định dạng %.4f cố định, dùng lại nguyên văn khi tái tính commit
	ImageSHA256 string `json:"imageSha256"`
	CommitSalt  string `json:"commitSalt"` // hex, lưu riêng để tái tính commit khi xác minh
}

// ExpectedSetRecord: tập phiếu dự kiến của một lô (PM-04). Refs là danh sách commitment hex.
// RecorderID/LockedBy là định danh client (ctx.GetClientIdentity().GetID()), DÙNG ĐỂ chặn
// cùng một người vừa đăng ký vừa khóa (PM-04 bổ sung theo EXECUTION ORDER §5).
// Supersedes/Reason chỉ có khi tập này sinh ra từ ProposeSupersedeExpectedSet.
type ExpectedSetRecord struct {
	SetID      string   `json:"setId"`
	Refs       []string `json:"refs"`
	Status     string   `json:"status"` // OPEN -> LOCKED -> (SUPERSEDED, chỉ khi chưa commit)
	Attested   bool     `json:"attestedEmpty"`
	Recorder   string   `json:"recorder"`   // MSP của người đăng ký đầu tiên
	RecorderID string   `json:"recorderId"` // định danh duy nhất người đăng ký đầu tiên
	LockedBy   string   `json:"lockedBy,omitempty"`
	Supersedes string   `json:"supersedes,omitempty"` // setID bị thay thế, nếu có
	Reason     string   `json:"reason,omitempty"`
	CreatedAt  string   `json:"createdAt"`
}

// BatchRecord: lô đã đóng. Root/Count do chaincode tự tính từ expected set đã khóa,
// không nhận root/count từ client (PM-04).
type BatchRecord struct {
	BatchID   string `json:"batchId"`
	SetID     string `json:"setId"`
	Root      string `json:"root"` // rỗng nếu lô là lô rỗng đã được xác nhận (AttestEmptySet)
	Count     int    `json:"count"`
	Recorder  string `json:"recorder"`
	Status    string `json:"status"`
	CreatedAt string `json:"createdAt"`
}

type BallotChaincode struct {
	contractapi.Contract
}

// requireMSP kiểm tra danh tính người gọi (MSP) thuộc nhóm được phép.
func requireMSP(ctx contractapi.TransactionContextInterface, allowed ...string) (string, error) {
	id, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return "", err
	}
	for _, a := range allowed {
		if id == a {
			return id, nil
		}
	}
	return "", fmt.Errorf("MSP %s không được phép thực hiện thao tác này", id)
}

// requireRole kiểm tra thuộc tính nghiệp vụ (role) của danh tính, tách biệt với MSP:
// hai danh tính cùng một MSP có thể có role nghiệp vụ khác nhau (PM-01).
func requireRole(ctx contractapi.TransactionContextInterface, role string) error {
	v, found, err := ctx.GetClientIdentity().GetAttributeValue("role")
	if err != nil {
		return err
	}
	if !found || v != role {
		return fmt.Errorf("role %q không được phép thực hiện thao tác này (cần %q)", v, role)
	}
	return nil
}

// requireMSPRole kết hợp hai điều kiện: tổ chức VÀ vai trò nghiệp vụ.
func requireMSPRole(ctx contractapi.TransactionContextInterface, msp, role string) (string, error) {
	id, err := requireMSP(ctx, msp)
	if err != nil {
		return "", err
	}
	if err := requireRole(ctx, role); err != nil {
		return "", err
	}
	return id, nil
}

// validPred: nhãn pipeline được phép ghi (khớp configs/config.yaml, thêm PENDING_REVIEW).
var validPred = map[string]bool{"valid": true, "blank": true, "erased": true, "wrong_mark": true,
	"multi_mark": true, "PENDING_REVIEW": true}

// requireHex kiểm tra chuỗi là hex CHỮ THƯỜNG đúng số byte: chữ hoa sẽ tạo khóa sổ cái khác cho cùng một
// giá trị (B-022). Từ chối, không tự đổi sang chữ thường.
func requireHex(name, v string, nbytes int) error {
	b, err := hex.DecodeString(v)
	if err != nil || len(b) != nbytes || v != strings.ToLower(v) {
		return fmt.Errorf("%s phải là hex chữ thường %d byte", name, nbytes)
	}
	return nil
}

func requireSHA256(name, v string) error { return requireHex(name, v, sha256.Size) }

// txTimestamp: giờ giao dịch do mạng Fabric gán (xác định, đồng thuận được), RFC3339 UTC.
// Dùng cho mọi trường CreatedAt/audit — không dùng time.Now() (không xác định giữa các peer).
func txTimestamp(ctx contractapi.TransactionContextInterface) (string, error) {
	ts, err := ctx.GetStub().GetTxTimestamp()
	if err != nil {
		return "", err
	}
	return time.Unix(ts.Seconds, int64(ts.Nanos)).UTC().Format(time.RFC3339Nano), nil
}

// clientID: định danh duy nhất của caller (khác MSP/role) — dùng để chặn cùng một người
// vừa đăng ký vừa khóa một expected set (PM-04).
func clientID(ctx contractapi.TransactionContextInterface) (string, error) {
	return ctx.GetClientIdentity().GetID()
}

// auditEvent: ghi sự kiện kiểm toán (NFR-11). action+objectKey+actor+role+reason tạo thành
// dấu vết có thể tái dựng từ lịch sử block mà không cần sổ cái lưu thêm state.
func auditEvent(ctx contractapi.TransactionContextInterface, action, objectKey, actorMSP, actorRole, reason string) error {
	ts, err := txTimestamp(ctx)
	if err != nil {
		return err
	}
	payload, err := json.Marshal(map[string]string{
		"action": action, "object": objectKey, "actorMsp": actorMSP, "actorRole": actorRole,
		"reason": reason, "ts": ts, "txId": ctx.GetStub().GetTxID(),
	})
	if err != nil {
		return err
	}
	return ctx.GetStub().SetEvent("ballot.audit."+action, payload)
}

// putNew ghi một khóa MỘT LẦN: không ghi đè, để bản ghi không thể bị sửa sau khi đã commit.
func putNew(ctx contractapi.TransactionContextInterface, key string, v interface{}) error {
	existing, err := ctx.GetStub().GetState(key)
	if err != nil {
		return err
	}
	if existing != nil {
		return fmt.Errorf("khóa %s đã tồn tại, không ghi đè", key)
	}
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return ctx.GetStub().PutState(key, b)
}

// putNewPrivate: tương tự putNew nhưng cho private data (chống ghi đè pseudoID bị tái sử dụng).
func putNewPrivate(ctx contractapi.TransactionContextInterface, coll, key string, v interface{}) error {
	existing, err := ctx.GetStub().GetPrivateData(coll, key)
	if err != nil {
		return err
	}
	if existing != nil {
		return errors.New("khóa private đã tồn tại, không ghi đè") // không in khóa: imgidx chứa hash ảnh
	}
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return ctx.GetStub().PutPrivateData(coll, key, b)
}

// canonicalBallot: thứ tự trường cố định, dùng để tính commit. Phải khớp
// modules/ballot-validation-ai/src/commitment.py (hàm canonical). pseudoID/imageSHA là hex,
// pred thuộc tập đóng validPred, conf định dạng %.4f cố định — không trường nào chứa '|',
// nên không có nhập nhằng phân cách.
func canonicalBallot(pseudoID, pred string, conf float64, imageSHA string) []byte {
	return []byte(fmt.Sprintf("%s|%s|%.4f|%s", pseudoID, pred, conf, imageSHA))
}

func computeCommit(salt []byte, pseudoID, pred string, conf float64, imageSHA string) string {
	h := sha256.Sum256(append(append([]byte{}, salt...), canonicalBallot(pseudoID, pred, conf, imageSHA)...))
	return hex.EncodeToString(h[:])
}

func (c *BallotChaincode) RecordModelAnchor(ctx contractapi.TransactionContextInterface, modelSHA, manifestSHA string) error {
	msp, err := requireMSP(ctx, mspCommission)
	if err != nil {
		return err
	}
	if err := requireSHA256("modelSHA", modelSHA); err != nil {
		return err
	}
	if err := requireSHA256("manifestSHA", manifestSHA); err != nil {
		return err
	}
	if err := putNew(ctx, "model:"+modelSHA, map[string]string{"modelSha256": modelSHA, "manifestSha256": manifestSHA, "recorder": msp}); err != nil {
		return err
	}
	return auditEvent(ctx, "RecordModelAnchor", "model:"+modelSHA, msp, "", "")
}

// RecordBallot ghi một phiếu: public state chỉ nhận "commit" (cam kết), bản ghi đầy đủ
// (pred/conf/imageSha256/salt) đi qua transient và chỉ vào private collection (WP-01).
// pseudoID thay cho tên file làm định danh công khai — client tự sinh, không liên quan tới file/cử tri.
// imgidx (chỉ trong private collection) chặn ghi lại cùng một ảnh KHAI BÁO; không phát hiện ảnh quét lại
// hoặc hash khai sai. Thông báo lỗi không được chứa hash ảnh, salt, nhãn hay conf.
func (c *BallotChaincode) RecordBallot(ctx contractapi.TransactionContextInterface, pseudoID, commit string) error {
	msp, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer)
	if err != nil {
		return err
	}
	if err := requireHex("pseudoID", pseudoID, pseudoIDSize); err != nil {
		return err
	}
	if err := requireSHA256("commit", commit); err != nil {
		return err
	}
	transient, err := ctx.GetStub().GetTransient()
	if err != nil {
		return err
	}
	salt := transient["salt"]
	if len(salt) != saltSize {
		return fmt.Errorf("transient 'salt' phải dài đúng %d byte", saltSize)
	}
	recordJSON, ok := transient["record"]
	if !ok {
		return fmt.Errorf("thiếu transient 'record'")
	}
	var rec struct {
		Pred        string `json:"pred"`
		Conf        string `json:"conf"`
		ImageSha256 string `json:"imageSha256"`
	}
	if err := json.Unmarshal(recordJSON, &rec); err != nil {
		return errors.New("transient 'record' không đúng định dạng")
	}
	if !validPred[rec.Pred] {
		return errors.New("nhãn không thuộc tập cho phép")
	}
	confF, err := strconv.ParseFloat(rec.Conf, 64)
	if err != nil || !(confF >= 0 && confF <= 1) {
		return errors.New("conf phải là số trong [0,1]")
	}
	if err := requireSHA256("imageSha256", rec.ImageSha256); err != nil {
		return err
	}
	if computeCommit(salt, pseudoID, rec.Pred, confF, rec.ImageSha256) != commit {
		return fmt.Errorf("commit không khớp với bản ghi private đi kèm")
	}
	// Kiểm tra hết các khóa private trước lần ghi đầu tiên (putNew tự kiểm tra ballotcommit).
	privKey, imageKey := "ballotpriv:"+pseudoID, "imgidx:"+rec.ImageSha256
	for _, k := range []struct{ key, msg string }{
		{privKey, "pseudoID đã được dùng"},
		{imageKey, "ảnh khai báo đã được ghi trước đó"},
	} {
		existing, err := ctx.GetStub().GetPrivateData(privateColl, k.key)
		if err != nil {
			return err
		}
		if existing != nil {
			return errors.New(k.msg)
		}
	}
	if err := putNew(ctx, "ballotcommit:"+commit, BallotCommitRecord{commit, msp}); err != nil {
		return err
	}
	priv := BallotPrivateRecord{pseudoID, rec.Pred, fmt.Sprintf("%.4f", confF), rec.ImageSha256, hex.EncodeToString(salt)}
	if err := putNewPrivate(ctx, privateColl, privKey, priv); err != nil {
		return err
	}
	if err := putNewPrivate(ctx, privateColl, imageKey, pseudoID); err != nil {
		return err
	}
	// Audit event KHÔNG chứa pred/conf/imageSha256/pseudoID gốc-liên-kết — chỉ commit (đã công khai)
	// và pseudoID (đã là định danh ẩn danh, không phải tên file/cử tri).
	return auditEvent(ctx, "RecordBallot", "ballotcommit:"+commit, msp, roleCountingOfficer, "")
}

// GetBallotCommit: đọc công khai — chỉ trả về cam kết, không có pred/conf/imageSha256.
func (c *BallotChaincode) GetBallotCommit(ctx contractapi.TransactionContextInterface, commit string) (*BallotCommitRecord, error) {
	b, err := ctx.GetStub().GetState("ballotcommit:" + commit)
	if err != nil {
		return nil, err
	}
	if b == nil {
		return nil, fmt.Errorf("không có commit %s", commit)
	}
	var r BallotCommitRecord
	if err := json.Unmarshal(b, &r); err != nil {
		return nil, err
	}
	return &r, nil
}

// VerifyBallot: thành viên private collection (kiểm phiếu hoặc giám sát) đọc bản ghi private,
// tái tính commit và đối chiếu với cam kết công khai.
func (c *BallotChaincode) VerifyBallot(ctx contractapi.TransactionContextInterface, pseudoID string) (bool, error) {
	msp, err := ctx.GetClientIdentity().GetMSPID()
	if err != nil {
		return false, err
	}
	role, found, err := ctx.GetClientIdentity().GetAttributeValue("role")
	if err != nil {
		return false, err
	}
	allowed := (msp == mspCountingBoard && found && role == roleCountingOfficer) ||
		(msp == mspSupervisor && found && role == roleSupervisor)
	if !allowed {
		return false, fmt.Errorf("MSP/role %s/%s không được phép xác minh phiếu", msp, role)
	}
	priv, err := ctx.GetStub().GetPrivateData(privateColl, "ballotpriv:"+pseudoID)
	if err != nil {
		return false, err
	}
	if priv == nil {
		return false, fmt.Errorf("không đọc được private data của %s", pseudoID)
	}
	var rec BallotPrivateRecord
	if err := json.Unmarshal(priv, &rec); err != nil {
		return false, err
	}
	salt, err := hex.DecodeString(rec.CommitSalt)
	if err != nil {
		return false, err
	}
	confF, err := strconv.ParseFloat(rec.Conf, 64)
	if err != nil {
		return false, err
	}
	commit := computeCommit(salt, pseudoID, rec.Pred, confF, rec.ImageSHA256)
	pub, err := ctx.GetStub().GetState("ballotcommit:" + commit)
	if err != nil {
		return false, err
	}
	return pub != nil, nil
}

// RegisterExpectedBallots: counting officer đăng ký (có thể nhiều lần, cộng dồn) danh sách
// commitment dự kiến thuộc một lô, trước khi lô được khóa (PM-04).
// Mỗi ref thuộc tối đa một tập: refowner:<ref> -> setID, ghi một lần. Một ref sai làm từ chối cả yêu cầu.
func (c *BallotChaincode) RegisterExpectedBallots(ctx contractapi.TransactionContextInterface, setID, refsJSON string) error {
	msp, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer)
	if err != nil {
		return err
	}
	cid, err := clientID(ctx)
	if err != nil {
		return err
	}
	if setID == "" {
		return fmt.Errorf("setID rỗng")
	}
	var refs []string
	if err := json.Unmarshal([]byte(refsJSON), &refs); err != nil {
		return err
	}
	if len(refs) == 0 {
		return fmt.Errorf("refs rỗng: chưa hỗ trợ lô không có phiếu, AttestEmptySet đang tắt cho đến B03")
	}
	for _, r := range refs {
		if err := requireSHA256("ref", r); err != nil {
			return err
		}
	}
	key := "expectedset:" + setID
	b, err := ctx.GetStub().GetState(key)
	if err != nil {
		return err
	}
	var rec ExpectedSetRecord
	seen := map[string]bool{}
	if b != nil {
		if err := json.Unmarshal(b, &rec); err != nil {
			return err
		}
		if rec.Status != setOpen {
			return fmt.Errorf("tập %s không ở trạng thái OPEN", setID)
		}
		for _, r := range rec.Refs {
			seen[r] = true
		}
	} else {
		ts, err := txTimestamp(ctx)
		if err != nil {
			return err
		}
		rec = ExpectedSetRecord{SetID: setID, Status: setOpen, Recorder: msp, RecorderID: cid, CreatedAt: ts}
	}
	for _, r := range refs {
		if seen[r] {
			return fmt.Errorf("ref %s trùng lặp trong tập %s", r, setID)
		}
		owner, err := ctx.GetStub().GetState("refowner:" + r)
		if err != nil {
			return err
		}
		if owner != nil {
			return fmt.Errorf("ref %s đã thuộc một tập khác", r)
		}
		seen[r] = true
		rec.Refs = append(rec.Refs, r)
	}
	for _, r := range refs {
		if err := putNew(ctx, "refowner:"+r, setID); err != nil {
			return err
		}
	}
	b2, err := json.Marshal(rec)
	if err != nil {
		return err
	}
	if err := ctx.GetStub().PutState(key, b2); err != nil {
		return err
	}
	return auditEvent(ctx, "RegisterExpectedBallots", key, msp, roleCountingOfficer, "")
}

// LockExpectedSet: giám sát (Org3, role supervisor) khóa tập — sau khi khóa, refs bất biến.
func (c *BallotChaincode) LockExpectedSet(ctx contractapi.TransactionContextInterface, setID string) error {
	msp, err := requireMSPRole(ctx, mspSupervisor, roleSupervisor)
	if err != nil {
		return err
	}
	cid, err := clientID(ctx)
	if err != nil {
		return err
	}
	key := "expectedset:" + setID
	b, err := ctx.GetStub().GetState(key)
	if err != nil {
		return err
	}
	if b == nil {
		return fmt.Errorf("không có tập %s", setID)
	}
	var rec ExpectedSetRecord
	if err := json.Unmarshal(b, &rec); err != nil {
		return err
	}
	if rec.Status != setOpen {
		return fmt.Errorf("tập %s không ở trạng thái OPEN", setID)
	}
	if len(rec.Refs) == 0 {
		return fmt.Errorf("tập rỗng: không khóa được, AttestEmptySet đang tắt cho đến B03")
	}
	// Tách biệt vai trò tối thiểu (PM-04 bổ sung): người khóa phải khác người đăng ký,
	// kể cả khi cùng MSP/role (hai danh tính Org3/supervisor khác nhau là ngoại lệ hợp lệ).
	if rec.RecorderID != "" && rec.RecorderID == cid {
		return fmt.Errorf("người khóa tập %s không được trùng người đăng ký", setID)
	}
	rec.Status = setLocked
	rec.LockedBy = cid
	b2, err := json.Marshal(rec)
	if err != nil {
		return err
	}
	if err := ctx.GetStub().PutState(key, b2); err != nil {
		return err
	}
	return auditEvent(ctx, "LockExpectedSet", key, msp, roleSupervisor, "")
}

// disabledPendingB03 tắt mọi thao tác đóng, xác nhận rỗng hoặc thay thế một tập, vì chưa có phê duyệt của Org3
// gắn với đúng nội dung cuối cùng của tập (Q-04, PD-30 = b). Phải là câu lệnh đầu tiên của hàm; không thêm cờ hay
// cấu hình để bật lại. Thân hàm bên dưới chốt chặn giữ nguyên cho B03.
func disabledPendingB03() error {
	return errors.New("DISABLED_PENDING_B03_Q04")
}

// AttestEmptySet: giám sát xác nhận một điểm kiểm phiếu không nhận phiếu nào (lô rỗng hợp lệ,
// PM: "Hợp lệ, cần cơ chế xác nhận riêng"). Tạo trực tiếp ở trạng thái LOCKED, ghi một lần.
func (c *BallotChaincode) AttestEmptySet(ctx contractapi.TransactionContextInterface, setID string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	msp, err := requireMSPRole(ctx, mspSupervisor, roleSupervisor)
	if err != nil {
		return err
	}
	if setID == "" {
		return fmt.Errorf("setID rỗng")
	}
	cid, err := clientID(ctx)
	if err != nil {
		return err
	}
	ts, err := txTimestamp(ctx)
	if err != nil {
		return err
	}
	key := "expectedset:" + setID
	rec := ExpectedSetRecord{SetID: setID, Status: setLocked, Attested: true, Recorder: msp,
		RecorderID: cid, LockedBy: cid, CreatedAt: ts}
	if err := putNew(ctx, key, rec); err != nil {
		return err
	}
	return auditEvent(ctx, "AttestEmptySet", key, msp, roleSupervisor, "")
}

// CommitBatch đóng một lô: root/count do chaincode tự tính từ expected set đã khóa và đối chiếu
// với các commit thực có trên sổ cái — không nhận root/count từ client (PM-04).
func (c *BallotChaincode) CommitBatch(ctx contractapi.TransactionContextInterface, batchID, setID string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	msp, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer)
	if err != nil {
		return err
	}
	if batchID == "" || setID == "" {
		return fmt.Errorf("batchID hoặc setID rỗng")
	}
	sb, err := ctx.GetStub().GetState("expectedset:" + setID)
	if err != nil {
		return err
	}
	if sb == nil {
		return fmt.Errorf("không có tập %s", setID)
	}
	var set ExpectedSetRecord
	if err := json.Unmarshal(sb, &set); err != nil {
		return err
	}
	if set.Status != setLocked {
		return fmt.Errorf("tập %s chưa khóa", setID)
	}

	existing, err := ctx.GetStub().GetState("batch:" + batchID)
	if err != nil {
		return err
	}
	if existing != nil {
		var old BatchRecord
		if err := json.Unmarshal(existing, &old); err != nil {
			return err
		}
		if old.SetID == setID {
			return nil // retry an toàn: cùng nội dung, không ghi lại (idempotent)
		}
		return fmt.Errorf("batchID %s đã dùng cho tập khác (%s)", batchID, old.SetID)
	}

	var root string
	if len(set.Refs) == 0 {
		if !set.Attested {
			return fmt.Errorf("tập %s rỗng nhưng chưa được xác nhận qua AttestEmptySet", setID)
		}
	} else {
		for _, ref := range set.Refs {
			v, err := ctx.GetStub().GetState("ballotcommit:" + ref)
			if err != nil {
				return err
			}
			if v == nil {
				return fmt.Errorf("thiếu bản ghi trên sổ cái cho ref %s thuộc tập %s", ref, setID)
			}
		}
		root, err = merkle.Root(set.Refs)
		if err != nil {
			return err
		}
	}
	ts, err := txTimestamp(ctx)
	if err != nil {
		return err
	}
	if err := putNew(ctx, "batch:"+batchID, BatchRecord{batchID, setID, root, len(set.Refs), msp, "COMMITTED", ts}); err != nil {
		return err
	}
	// Chỉ mục ngược setID -> batchID: dùng để chặn supersede một tập đã commit (WP-02).
	if err := putNew(ctx, "batchofset:"+setID, batchID); err != nil {
		return err
	}
	return auditEvent(ctx, "CommitBatch", "batch:"+batchID, msp, roleCountingOfficer, "")
}

// VerifyBatch: tái tính từ expected set đã khóa và dữ liệu sổ cái — không nhận lá từ client.
func (c *BallotChaincode) VerifyBatch(ctx contractapi.TransactionContextInterface, batchID string) (bool, error) {
	b, err := ctx.GetStub().GetState("batch:" + batchID)
	if err != nil {
		return false, err
	}
	if b == nil {
		return false, fmt.Errorf("không có lô %s", batchID)
	}
	var rec BatchRecord
	if err := json.Unmarshal(b, &rec); err != nil {
		return false, err
	}
	sb, err := ctx.GetStub().GetState("expectedset:" + rec.SetID)
	if err != nil {
		return false, err
	}
	if sb == nil {
		return false, fmt.Errorf("không có tập %s", rec.SetID)
	}
	var set ExpectedSetRecord
	if err := json.Unmarshal(sb, &set); err != nil {
		return false, err
	}
	if len(set.Refs) != rec.Count {
		return false, nil
	}
	if len(set.Refs) == 0 {
		return set.Attested && rec.Root == "", nil
	}
	for _, ref := range set.Refs {
		v, err := ctx.GetStub().GetState("ballotcommit:" + ref)
		if err != nil {
			return false, err
		}
		if v == nil {
			return false, nil
		}
	}
	root, err := merkle.Root(set.Refs)
	if err != nil {
		return false, err
	}
	return root == rec.Root, nil
}

// ProposeSupersedeExpectedSet: sửa sai một expected set đã khóa nhưng CHƯA commit (WP-02,
// EXECUTION ORDER §5). Tạo một tập mới (newSetID, OPEN, Refs từ refsJSON) và đánh dấu tập cũ
// SUPERSEDED — Refs của tập cũ được giữ nguyên (không xóa lịch sử). Không cho supersede một
// tập đã có lô commit (batchofset tồn tại): sửa sai sau khi đã đóng lô cần một quy trình riêng
// (đảo lô) chưa được PM phê duyệt trong phạm vi Phase 1.
func (c *BallotChaincode) ProposeSupersedeExpectedSet(ctx contractapi.TransactionContextInterface, oldSetID, newSetID, refsJSON, reason string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	msp, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer)
	if err != nil {
		return err
	}
	if reason == "" {
		return fmt.Errorf("reason rỗng: phải nêu lý do supersede")
	}
	if oldSetID == "" || newSetID == "" || oldSetID == newSetID {
		return fmt.Errorf("oldSetID/newSetID không hợp lệ")
	}
	oldKey := "expectedset:" + oldSetID
	ob, err := ctx.GetStub().GetState(oldKey)
	if err != nil {
		return err
	}
	if ob == nil {
		return fmt.Errorf("không có tập %s", oldSetID)
	}
	var old ExpectedSetRecord
	if err := json.Unmarshal(ob, &old); err != nil {
		return err
	}
	if old.Status != setLocked {
		return fmt.Errorf("tập %s không ở trạng thái LOCKED, không thể supersede", oldSetID)
	}
	bb, err := ctx.GetStub().GetState("batchofset:" + oldSetID)
	if err != nil {
		return err
	}
	if bb != nil {
		return fmt.Errorf("tập %s đã có lô commit, không thể supersede", oldSetID)
	}
	var refs []string
	if err := json.Unmarshal([]byte(refsJSON), &refs); err != nil {
		return err
	}
	if len(refs) == 0 {
		return fmt.Errorf("refs rỗng: supersede sang tập rỗng chưa hỗ trợ, dùng AttestEmptySet cho setID mới sau khi supersede")
	}
	seen := map[string]bool{}
	for _, r := range refs {
		if err := requireSHA256("ref", r); err != nil {
			return err
		}
		if seen[r] {
			return fmt.Errorf("ref %s trùng lặp trong tập %s", r, newSetID)
		}
		seen[r] = true
	}
	cid, err := clientID(ctx)
	if err != nil {
		return err
	}
	ts, err := txTimestamp(ctx)
	if err != nil {
		return err
	}
	newRec := ExpectedSetRecord{SetID: newSetID, Refs: refs, Status: setOpen, Recorder: msp,
		RecorderID: cid, Supersedes: oldSetID, Reason: reason, CreatedAt: ts}
	if err := putNew(ctx, "expectedset:"+newSetID, newRec); err != nil {
		return err
	}
	old.Status = setSuperseded
	ob2, err := json.Marshal(old)
	if err != nil {
		return err
	}
	if err := ctx.GetStub().PutState(oldKey, ob2); err != nil {
		return err
	}
	return auditEvent(ctx, "ProposeSupersedeExpectedSet", oldKey+"->expectedset:"+newSetID, msp, roleCountingOfficer, reason)
}

func main() {
	cc, err := contractapi.NewChaincode(new(BallotChaincode))
	if err != nil {
		panic(err)
	}
	if err := cc.Start(); err != nil {
		panic(err)
	}
}
