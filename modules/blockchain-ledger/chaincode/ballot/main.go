// Chaincode ghi kết quả phân loại phiếu lên sổ cái Hyperledger Fabric.
// CHƯA KIỂM THỬ: cần chạy trên mạng Fabric thật (xem network/deploy.sh). Chỉ đã kiểm tra cú pháp (gofmt)
// và go test với stub giả trong CI.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"regexp"
	"slices"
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

	setProposed   = "PROPOSED"
	setLocked     = "LOCKED"
	setRejected   = "REJECTED"
	setClosed     = "CLOSED"
	setSuperseded = "SUPERSEDED"
)

// synthetic test values, not benchmarked, no production capacity (A-AC-08 còn mở).
const (
	maxSetRefsSyntheticTest   = 100
	maxBatchRefsSyntheticTest = 20
	maxRefsJSONLen            = maxSetRefsSyntheticTest * 80 // một ref dạng gọn cần 67 byte
)

// Dạng ID "mờ": client sinh ngẫu nhiên, để khóa công khai không mang địa điểm, nhãn hay số đếm.
var (
	setIDPattern   = regexp.MustCompile(`^set_[0-9a-f]{32}$`)
	batchIDPattern = regexp.MustCompile(`^batch_[0-9a-f]{32}$`)
	confPattern    = regexp.MustCompile(`^(0(\.\d{1,4})?|1(\.0{1,4})?)$`)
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

// ExpectedSetRecord: tập phiếu dự kiến (PM-04). Refs là danh sách commitment hex tăng dần, không đổi sau đăng ký.
// Định danh client chỉ lưu dạng mã băm (identityHash). Trường nào cũng luôn có mặt; chưa đặt thì là chuỗi rỗng.
type ExpectedSetRecord struct {
	SetID        string   `json:"setId"`
	Refs         []string `json:"refs"`
	Count        int      `json:"count"`
	Root         string   `json:"root"`
	Status       string   `json:"status"` // PROPOSED -> LOCKED hoặc REJECTED
	RecorderHash string   `json:"recorderHash"`
	ApproverHash string   `json:"approverHash"`
	ApprovalTxID string   `json:"approvalTxId"`
	Supersedes   string   `json:"supersedes"` // để dành cho B03
	ReasonCode   string   `json:"reasonCode"` // để dành cho B03
}

// BatchRecord: một phần liền nhau của một tập đã khóa, ghi một lần. Root/Count do chaincode tự tính.
type BatchRecord struct {
	BatchID      string   `json:"batchId"`
	SetID        string   `json:"setId"`
	Refs         []string `json:"refs"`
	Count        int      `json:"count"`
	Root         string   `json:"root"`
	RecorderHash string   `json:"recorderHash"`
}

// SetVerification: kết quả của VerifySet.
type SetVerification struct {
	Status   string `json:"status"`
	Verified bool   `json:"verified"`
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
// Dùng cho sự kiện audit — không dùng time.Now() (không xác định giữa các peer).
func txTimestamp(ctx contractapi.TransactionContextInterface) (string, error) {
	ts, err := ctx.GetStub().GetTxTimestamp()
	if err != nil {
		return "", err
	}
	return time.Unix(ts.Seconds, int64(ts.Nanos)).UTC().Format(time.RFC3339Nano), nil
}

// identityHash: mã băm định danh của caller, dùng để chặn cùng một định danh vừa đăng ký vừa khóa (PM-04).
// Không băm kèm MSP, nếu không hai tổ chức sẽ không bao giờ trùng. Đây là bút danh, không phải ẩn danh.
func identityHash(ctx contractapi.TransactionContextInterface) (string, error) {
	id, err := ctx.GetClientIdentity().GetID()
	if err != nil {
		return "", err
	}
	h := sha256.Sum256([]byte("ballot-identity-v1:" + id))
	return hex.EncodeToString(h[:]), nil
}

// requireID không lặp lại giá trị sai trong lỗi: nó có thể mang địa điểm, nhãn hay dữ liệu khác.
func requireID(name string, pattern *regexp.Regexp, v string) error {
	if !pattern.MatchString(v) {
		return fmt.Errorf("%s không đúng dạng %s", name, pattern)
	}
	return nil
}

func strictlyAscending(refs []string) bool {
	for i := 1; i < len(refs); i++ {
		if refs[i-1] >= refs[i] {
			return false
		}
	}
	return true
}

// parseRefs: ít nhất một ref, mỗi ref là SHA-256 hex, tăng dần nghiêm ngặt. Lỗi không lặp lại dữ liệu nhận được.
func parseRefs(refsJSON string) ([]string, error) {
	if len(refsJSON) > maxRefsJSONLen {
		return nil, fmt.Errorf("refsJSON dài quá %d byte", maxRefsJSONLen)
	}
	var refs []string
	if err := json.Unmarshal([]byte(refsJSON), &refs); err != nil {
		return nil, errors.New("refs phải là danh sách JSON các chuỗi")
	}
	if len(refs) == 0 {
		return nil, errors.New("số refs phải từ 1 đến giới hạn")
	}
	for _, r := range refs {
		if err := requireSHA256("ref", r); err != nil {
			return nil, err
		}
	}
	if !strictlyAscending(refs) {
		return nil, errors.New("refs phải tăng dần nghiêm ngặt, không lặp")
	}
	return refs, nil
}

// contiguous: refs là một đoạn liền nhau, khác rỗng, của setRefs.
func contiguous(setRefs, refs []string) bool {
	if len(refs) == 0 {
		return false
	}
	i := slices.Index(setRefs, refs[0])
	return i >= 0 && i+len(refs) <= len(setRefs) && slices.Equal(setRefs[i:i+len(refs)], refs)
}

// matchesSnapshot: refs tăng dần và đúng với count, root đã lưu.
func matchesSnapshot(refs []string, count int, root string) bool {
	if count != len(refs) || !strictlyAscending(refs) {
		return false
	}
	got, err := merkle.Root(refs)
	return err == nil && got == root
}

// getJSON đọc một khóa public; found = false nếu khóa không có.
func getJSON(ctx contractapi.TransactionContextInterface, key string, v interface{}) (found bool, err error) {
	b, err := ctx.GetStub().GetState(key)
	if err != nil || b == nil {
		return false, err
	}
	return true, json.Unmarshal(b, v)
}

func putJSON(ctx contractapi.TransactionContextInterface, key string, v interface{}) error {
	b, err := json.Marshal(v)
	if err != nil {
		return err
	}
	return ctx.GetStub().PutState(key, b)
}

// loadSet: tập phải tồn tại. Người gọi kiểm tra dạng setID trước.
func loadSet(ctx contractapi.TransactionContextInterface, setID string) (rec ExpectedSetRecord, err error) {
	found, err := getJSON(ctx, "expectedset:"+setID, &rec)
	if err == nil && !found {
		err = fmt.Errorf("không có tập %s", setID)
	}
	return rec, err
}

// allRecorded: mọi ref đều có ballotcommit. Đọc từng khóa để Fabric đưa vào read set.
func allRecorded(ctx contractapi.TransactionContextInterface, refs []string) (bool, error) {
	all := true
	for _, ref := range refs {
		v, err := ctx.GetStub().GetState("ballotcommit:" + ref)
		if err != nil {
			return false, err
		}
		all = all && v != nil
	}
	return all, nil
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

// RecordModelAnchor chỉ giới hạn theo MSP (Org1), không theo role: role là quyết định còn mở (Q3.5, D-13.4).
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
	// Sau object chỉ được còn khoảng trắng.
	dec := json.NewDecoder(bytes.NewReader(recordJSON))
	dec.DisallowUnknownFields()
	bad := errors.New("transient 'record' không đúng định dạng")
	if err := dec.Decode(&rec); err != nil {
		return bad
	}
	if _, err := dec.Token(); err != io.EOF {
		return bad
	}
	if !validPred[rec.Pred] {
		return errors.New("nhãn không thuộc tập cho phép")
	}
	if !confPattern.MatchString(rec.Conf) {
		return errors.New("conf phải là số trong [0,1], tối đa 4 chữ số thập phân")
	}
	confF, err := strconv.ParseFloat(rec.Conf, 64)
	if err != nil {
		return err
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
	if err := requireSHA256("commit", commit); err != nil {
		return nil, err
	}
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
	if err := requireHex("pseudoID", pseudoID, pseudoIDSize); err != nil {
		return false, err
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
	if rec.PseudoID != pseudoID {
		return false, nil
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

// RegisterExpectedBallots: counting officer đăng ký toàn bộ một tập trong một lần gọi; sau đó refs không đổi.
// Mỗi ref thuộc tối đa một tập: refowner:<ref> -> setID. Một ref sai làm từ chối cả yêu cầu.
func (c *BallotChaincode) RegisterExpectedBallots(ctx contractapi.TransactionContextInterface, setID, refsJSON string) error {
	msp, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer)
	if err != nil {
		return err
	}
	if err := requireID("setID", setIDPattern, setID); err != nil {
		return err
	}
	refs, err := parseRefs(refsJSON)
	if err != nil {
		return err
	}
	if len(refs) > maxSetRefsSyntheticTest {
		return fmt.Errorf("số refs phải từ 1 đến %d", maxSetRefsSyntheticTest)
	}
	key := "expectedset:" + setID
	existing, err := ctx.GetStub().GetState(key)
	if err != nil {
		return err
	}
	if existing != nil {
		return fmt.Errorf("tập đã tồn tại: %s (setID không dùng lại)", setID)
	}
	for _, r := range refs {
		owner, err := ctx.GetStub().GetState("refowner:" + r)
		if err != nil {
			return err
		}
		if owner != nil {
			return errors.New("một ref đã thuộc một tập khác")
		}
	}
	recorder, err := identityHash(ctx)
	if err != nil {
		return err
	}
	root, err := merkle.Root(refs)
	if err != nil {
		return err
	}
	for _, r := range refs {
		if err := putNew(ctx, "refowner:"+r, setID); err != nil {
			return err
		}
	}
	rec := ExpectedSetRecord{SetID: setID, Refs: refs, Count: len(refs), Root: root, Status: setProposed, RecorderHash: recorder}
	if err := putNew(ctx, key, rec); err != nil {
		return err
	}
	return auditEvent(ctx, "RegisterExpectedBallots", key, msp, roleCountingOfficer, "")
}

// LockExpectedSet: giám sát (Org3, role supervisor) phê duyệt đúng snapshot của tập bằng count và root.
// Client phải lấy hai giá trị này từ nguồn độc lập với sổ cái; chaincode không kiểm được điều đó.
func (c *BallotChaincode) LockExpectedSet(ctx contractapi.TransactionContextInterface, setID string, count int, root string) error {
	msp, err := requireMSPRole(ctx, mspSupervisor, roleSupervisor)
	if err != nil {
		return err
	}
	if err := requireID("setID", setIDPattern, setID); err != nil {
		return err
	}
	rec, err := loadSet(ctx, setID)
	if err != nil {
		return err
	}
	if rec.Status != setProposed {
		return fmt.Errorf("tập %s không ở trạng thái PROPOSED", setID)
	}
	if count != rec.Count || root != rec.Root {
		return fmt.Errorf("count hoặc root không khớp tập %s", setID)
	}
	approver, err := identityHash(ctx)
	if err != nil {
		return err
	}
	// Tách biệt vai trò tối thiểu (PM-04): hai định danh khác nhau, chưa chắc là hai người (B-008).
	if approver == rec.RecorderHash {
		return fmt.Errorf("người khóa tập %s không được trùng người đăng ký", setID)
	}
	// Chỉ khóa tập chia lô được đến hết: mọi ref đã có ballotcommit.
	recorded, err := allRecorded(ctx, rec.Refs)
	if err != nil {
		return err
	}
	if !recorded {
		return fmt.Errorf("tập %s có ref chưa có ballotcommit", setID)
	}
	rec.Status, rec.ApproverHash, rec.ApprovalTxID = setLocked, approver, ctx.GetStub().GetTxID()
	key := "expectedset:" + setID
	if err := putJSON(ctx, key, rec); err != nil {
		return err
	}
	return auditEvent(ctx, "LockExpectedSet", key, msp, roleSupervisor, "")
}

// RejectExpectedSet: giám sát từ chối một tập chưa khóa; các ref được giải phóng, setID không dùng lại.
func (c *BallotChaincode) RejectExpectedSet(ctx contractapi.TransactionContextInterface, setID string) error {
	msp, err := requireMSPRole(ctx, mspSupervisor, roleSupervisor)
	if err != nil {
		return err
	}
	if err := requireID("setID", setIDPattern, setID); err != nil {
		return err
	}
	rec, err := loadSet(ctx, setID)
	if err != nil {
		return err
	}
	if rec.Status != setProposed {
		return fmt.Errorf("tập %s không ở trạng thái PROPOSED", setID)
	}
	for _, r := range rec.Refs {
		if err := ctx.GetStub().DelState("refowner:" + r); err != nil {
			return err
		}
	}
	rec.Status = setRejected
	key := "expectedset:" + setID
	if err := putJSON(ctx, key, rec); err != nil {
		return err
	}
	return auditEvent(ctx, "RejectExpectedSet", key, msp, roleSupervisor, "")
}

// disabledPendingB03 tắt mọi thao tác đóng, xác nhận rỗng hoặc thay thế một tập, vì chưa có phê duyệt của Org3
// gắn với đúng nội dung cuối cùng của tập (Q-04, PD-30 = b). Phải là câu lệnh đầu tiên của hàm; không thêm cờ hay
// cấu hình để bật lại. Thân cũ của ba hàm dưới đây nằm trong lịch sử Git; B03 viết lại.
func disabledPendingB03() error {
	return errors.New("DISABLED_PENDING_B03_Q04")
}

// AttestEmptySet: bị tắt cho đến B03.
func (c *BallotChaincode) AttestEmptySet(ctx contractapi.TransactionContextInterface, setID string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	return disabledPendingB03()
}

// CommitBatch: bị tắt cho đến B03. Logic chia lô nằm ở commitBatch, chỉ test gọi.
func (c *BallotChaincode) CommitBatch(ctx contractapi.TransactionContextInterface, batchID, setID, refsJSON string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	return disabledPendingB03()
}

// commitBatch ghi một lô gồm một đoạn liền nhau của tập đã khóa. Tự giữ mọi kiểm tra, kể cả tổ chức, vai trò
// và trạng thái, để B03 chỉ việc bỏ chốt chặn của CommitBatch. Trước B03 không hàm nào ở đây được gọi nó.
func (c *BallotChaincode) commitBatch(ctx contractapi.TransactionContextInterface, batchID, setID, refsJSON string) error {
	msp, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer)
	if err != nil {
		return err
	}
	if err := requireID("batchID", batchIDPattern, batchID); err != nil {
		return err
	}
	if err := requireID("setID", setIDPattern, setID); err != nil {
		return err
	}
	refs, err := parseRefs(refsJSON)
	if err != nil {
		return err
	}
	if len(refs) > maxBatchRefsSyntheticTest {
		return fmt.Errorf("số refs phải từ 1 đến %d", maxBatchRefsSyntheticTest)
	}
	key := "batch:" + batchID
	var old BatchRecord
	found, err := getJSON(ctx, key, &old)
	if err != nil {
		return err
	}
	if found {
		if old.SetID == setID && slices.Equal(old.Refs, refs) {
			return nil // gửi lại đúng nội dung: không ghi lại
		}
		return fmt.Errorf("batchID đã được dùng: %s", batchID)
	}
	set, err := loadSet(ctx, setID)
	if err != nil {
		return err
	}
	if set.Status != setLocked {
		return fmt.Errorf("tập %s không ở trạng thái LOCKED", setID)
	}
	for _, r := range refs {
		if !slices.Contains(set.Refs, r) {
			return fmt.Errorf("có ref không thuộc tập %s", setID)
		}
	}
	recorded, err := allRecorded(ctx, refs)
	if err != nil {
		return err
	}
	if !recorded {
		return fmt.Errorf("tập %s có ref chưa có ballotcommit", setID)
	}
	// Đoạn liền nhau: không ai tự chọn được, ví dụ, riêng các phiếu cùng một nhãn vào một lô.
	if !contiguous(set.Refs, refs) {
		return fmt.Errorf("refs không phải một đoạn liền nhau của tập %s", setID)
	}
	for _, r := range refs {
		used, err := ctx.GetStub().GetState("refbatch:" + r)
		if err != nil {
			return err
		}
		if used != nil {
			return errors.New("một ref đã thuộc một lô khác")
		}
	}
	recorder, err := identityHash(ctx)
	if err != nil {
		return err
	}
	root, err := merkle.Root(refs)
	if err != nil {
		return err
	}
	if err := putNew(ctx, key, BatchRecord{batchID, setID, refs, len(refs), root, recorder}); err != nil {
		return err
	}
	for _, r := range refs {
		if err := putNew(ctx, "refbatch:"+r, batchID); err != nil {
			return err
		}
	}
	return auditEvent(ctx, "CommitBatch", key, msp, roleCountingOfficer, "")
}

// VerifyBatch: tái tính từ bản ghi lô và sổ cái, không nhận lá từ client. True KHÔNG có nghĩa là tập đã đóng.
func (c *BallotChaincode) VerifyBatch(ctx contractapi.TransactionContextInterface, batchID string) (bool, error) {
	if err := requireID("batchID", batchIDPattern, batchID); err != nil {
		return false, err
	}
	var rec BatchRecord
	found, err := getJSON(ctx, "batch:"+batchID, &rec)
	if err != nil {
		return false, err
	}
	if !found {
		return false, errors.New("không có lô")
	}
	var set ExpectedSetRecord
	found, err = getJSON(ctx, "expectedset:"+rec.SetID, &set)
	if err != nil || !found || !matchesSnapshot(rec.Refs, rec.Count, rec.Root) {
		return false, err
	}
	if (set.Status != setLocked && set.Status != setClosed) || !contiguous(set.Refs, rec.Refs) {
		return false, nil
	}
	for _, ref := range rec.Refs {
		var owner string
		if _, err := getJSON(ctx, "refbatch:"+ref, &owner); err != nil {
			return false, err
		}
		if owner != batchID {
			return false, nil
		}
	}
	return allRecorded(ctx, rec.Refs)
}

// VerifySet: verified chỉ đúng khi tập đã CLOSED và các lô phủ kín nó. KHÔNG cho biết mọi phiếu đã ghi
// đều nằm trong một tập.
func (c *BallotChaincode) VerifySet(ctx contractapi.TransactionContextInterface, setID string) (*SetVerification, error) {
	if err := requireID("setID", setIDPattern, setID); err != nil {
		return nil, err
	}
	set, err := loadSet(ctx, setID)
	if err != nil {
		return nil, err
	}
	result := &SetVerification{Status: set.Status}
	if set.Status != setClosed {
		return result, nil
	}
	if len(set.Refs) == 0 {
		result.Verified = set.Count == 0 && set.Root == ""
		return result, nil
	}
	if !matchesSnapshot(set.Refs, set.Count, set.Root) {
		return result, nil
	}
	recorded, err := allRecorded(ctx, set.Refs)
	if err != nil || !recorded {
		return result, err
	}
	batchRefs := map[string][]string{} // refs của các lô đã kiểm tra đúng
	for _, ref := range set.Refs {
		var batchID string
		found, err := getJSON(ctx, "refbatch:"+ref, &batchID)
		if err != nil || !found {
			return result, err
		}
		refs, known := batchRefs[batchID]
		if !known {
			var batch BatchRecord
			found, err = getJSON(ctx, "batch:"+batchID, &batch)
			if err != nil || !found || batch.SetID != setID {
				return result, err
			}
			ok, err := c.VerifyBatch(ctx, batchID)
			if err != nil || !ok {
				return result, err
			}
			refs = batch.Refs
			batchRefs[batchID] = refs
		}
		if !slices.Contains(refs, ref) { // refbatch trỏ tới lô không chứa ref này (Q3.21)
			return result, nil
		}
	}
	result.Verified = true
	return result, nil
}

// ListUnbatchedRefs: các ref của tập LOCKED hoặc CLOSED chưa vào lô nào. Client chỉ evaluate, không submit.
func (c *BallotChaincode) ListUnbatchedRefs(ctx contractapi.TransactionContextInterface, setID string) ([]string, error) {
	if _, err := requireMSPRole(ctx, mspCountingBoard, roleCountingOfficer); err != nil {
		if _, err := requireMSPRole(ctx, mspSupervisor, roleSupervisor); err != nil {
			return nil, err
		}
	}
	if err := requireID("setID", setIDPattern, setID); err != nil {
		return nil, err
	}
	set, err := loadSet(ctx, setID)
	if err != nil {
		return nil, err
	}
	if set.Status != setLocked && set.Status != setClosed {
		return nil, fmt.Errorf("tập %s không ở trạng thái LOCKED hoặc CLOSED", setID)
	}
	missing := []string{}
	for _, ref := range set.Refs {
		used, err := ctx.GetStub().GetState("refbatch:" + ref)
		if err != nil {
			return nil, err
		}
		if used == nil {
			missing = append(missing, ref)
		}
	}
	return missing, nil
}

// ProposeSupersedeExpectedSet: bị tắt cho đến B03.
func (c *BallotChaincode) ProposeSupersedeExpectedSet(ctx contractapi.TransactionContextInterface, oldSetID, newSetID, refsJSON, reason string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	return disabledPendingB03()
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
