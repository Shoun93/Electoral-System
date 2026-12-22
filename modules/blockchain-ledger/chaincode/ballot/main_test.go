package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/hyperledger/fabric-chaincode-go/v2/pkg/cid"
	"github.com/hyperledger/fabric-chaincode-go/v2/shim"
	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
	"google.golang.org/protobuf/types/known/timestamppb"
)

// txState là trạng thái sổ cái dùng chung giữa nhiều fakeStub (nhiều danh tính) trong một test,
// để mô phỏng nhiều giao dịch nối tiếp của các vai trò khác nhau trên cùng một "mạng".
// state/private/events chỉ chứa dữ liệu đã commit; lời ghi của giao dịch đang chạy nằm trong tx.
type txState struct {
	state, private map[string][]byte
	transient      map[string][]byte
	events         []fakeEvent
	txCounter      int
	tx             txBuffer
}

// txBuffer: lời ghi của một giao dịch. puts/privPuts/setEvents đếm mọi lần GỌI ghi, kể cả khi giao dịch
// bị từ chối: chỉ nhìn state sau cùng thì không thấy được, vì lời ghi của giao dịch lỗi luôn bị bỏ.
type txBuffer struct {
	state, private            map[string][]byte
	event                     *fakeEvent
	puts, privPuts, setEvents int
}

type fakeEvent struct {
	Name    string
	Payload []byte
}

// runTx chạy một giao dịch như Fabric: đọc chỉ thấy dữ liệu đã commit, lời ghi được giữ lại khi thành công
// và bị bỏ khi có lỗi, mỗi giao dịch chỉ còn sự kiện cuối cùng. Không mô phỏng MVCC hay endorsement.
func runTx(ctx contractapi.TransactionContextInterface, f func() error) error {
	st := ctx.GetStub().(fakeStub).st
	st.txCounter++
	st.tx = txBuffer{state: map[string][]byte{}, private: map[string][]byte{}}
	if err := f(); err != nil {
		return err
	}
	for k, v := range st.tx.state {
		st.state[k] = v
	}
	for k, v := range st.tx.private {
		st.private[k] = v
	}
	if st.tx.event != nil {
		st.events = append(st.events, *st.tx.event)
	}
	return nil
}

// testCC: BallotChaincode mà mỗi lời gọi ghi là một giao dịch riêng.
type testCC struct{ BallotChaincode }

type txCtx = contractapi.TransactionContextInterface

func (c *testCC) RecordModelAnchor(ctx txCtx, modelSHA, manifestSHA string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.RecordModelAnchor(ctx, modelSHA, manifestSHA) })
}
func (c *testCC) RecordBallot(ctx txCtx, pseudoID, commit string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.RecordBallot(ctx, pseudoID, commit) })
}
func (c *testCC) RegisterExpectedBallots(ctx txCtx, setID, refsJSON string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.RegisterExpectedBallots(ctx, setID, refsJSON) })
}
func (c *testCC) LockExpectedSet(ctx txCtx, setID string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.LockExpectedSet(ctx, setID) })
}
func (c *testCC) AttestEmptySet(ctx txCtx, setID string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.AttestEmptySet(ctx, setID) })
}
func (c *testCC) CommitBatch(ctx txCtx, batchID, setID string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.CommitBatch(ctx, batchID, setID) })
}
func (c *testCC) ProposeSupersedeExpectedSet(ctx txCtx, oldSetID, newSetID, refsJSON, reason string) error {
	return runTx(ctx, func() error {
		return c.BallotChaincode.ProposeSupersedeExpectedSet(ctx, oldSetID, newSetID, refsJSON, reason)
	})
}

type fakeStub struct {
	shim.ChaincodeStubInterface
	st *txState
}

func (s fakeStub) GetState(k string) ([]byte, error)          { return s.st.state[k], nil }
func (s fakeStub) GetPrivateData(_, k string) ([]byte, error) { return s.st.private[k], nil }
func (s fakeStub) GetTransient() (map[string][]byte, error)   { return s.st.transient, nil }
func (s fakeStub) PutState(k string, v []byte) error {
	s.st.tx.puts++
	s.st.tx.state[k] = v
	return nil
}
func (s fakeStub) PutPrivateData(_, k string, v []byte) error {
	s.st.tx.privPuts++
	s.st.tx.private[k] = v
	return nil
}
func (s fakeStub) SetEvent(name string, payload []byte) error {
	s.st.tx.setEvents++
	s.st.tx.event = &fakeEvent{name, payload}
	return nil
}

// GetTxTimestamp: giờ giả lập cố định (không phải time.Now()) để test xác định được.
func (s fakeStub) GetTxTimestamp() (*timestamppb.Timestamp, error) {
	return timestamppb.New(time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC)), nil
}

// GetTxID: duy nhất cho mỗi giao dịch (runTx).
func (s fakeStub) GetTxID() string { return "tx" + strconv.Itoa(s.st.txCounter) }

type fakeID struct {
	cid.ClientIdentity
	msp, role, id string
}

func (f fakeID) GetMSPID() (string, error) { return f.msp, nil }
func (f fakeID) GetID() (string, error) {
	if f.id != "" {
		return f.id, nil
	}
	return f.msp + "/" + f.role, nil
}
func (f fakeID) GetAttributeValue(name string) (string, bool, error) {
	if name == "role" {
		return f.role, f.role != "", nil
	}
	return "", false, nil
}

func newLedger() *txState {
	return &txState{state: map[string][]byte{}, private: map[string][]byte{}}
}

func ctxAs(st *txState, msp, role string) *contractapi.TransactionContext {
	return ctxAsID(st, msp, role, "")
}

// ctxAsID: như ctxAs nhưng cho phép ép định danh client cụ thể — dùng để test ràng buộc
// "người khóa phải khác người đăng ký" (PM-04), nơi hai lời gọi cần CÙNG định danh.
func ctxAsID(st *txState, msp, role, id string) *contractapi.TransactionContext {
	ctx := &contractapi.TransactionContext{}
	ctx.SetStub(fakeStub{st: st})
	ctx.SetClientIdentity(fakeID{msp: msp, role: role, id: id})
	return ctx
}

var testSalt = strings.Repeat("k", saltSize)

func recordJSON(pred, conf, imageSHA string) []byte {
	b, _ := json.Marshal(map[string]string{"pred": pred, "conf": conf, "imageSha256": imageSHA})
	return b
}

var testImageSHA = strings.Repeat("cd", 32) // 64 ký tự hex giả lập
var testPseudoID = strings.Repeat("ab", 16) // 32 ký tự hex (16 byte)

// TestStubFabricSemantics: kiểm tra chính stub (B-019), để các test bên dưới có nghĩa.
func TestStubFabricSemantics(t *testing.T) {
	st := newLedger()
	ctx := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	stub := ctx.GetStub()
	write := func(result error) error {
		return runTx(ctx, func() error {
			_ = stub.PutState("k", []byte("v"))
			_ = stub.PutPrivateData(privateColl, "p", []byte("v"))
			_ = stub.SetEvent("first", nil)
			_ = stub.SetEvent("last", nil)
			if v, _ := stub.GetState("k"); v != nil {
				t.Fatal("GetState không được trả về lời ghi chưa commit")
			}
			if v, _ := stub.GetPrivateData(privateColl, "p"); v != nil {
				t.Fatal("GetPrivateData không được trả về lời ghi chưa commit")
			}
			return result
		})
	}
	if err := write(errors.New("từ chối")); err == nil {
		t.Fatal("runTx phải trả lại lỗi")
	}
	if len(st.state)+len(st.private)+len(st.events) != 0 {
		t.Fatal("lời ghi của giao dịch lỗi phải bị bỏ")
	}
	if st.tx.puts != 1 || st.tx.privPuts != 1 || st.tx.setEvents != 2 {
		t.Fatalf("phải đếm cả lời ghi của giao dịch lỗi: %+v", st.tx)
	}
	if err := write(nil); err != nil {
		t.Fatal(err)
	}
	if st.state["k"] == nil || st.private["p"] == nil || len(st.events) != 1 || st.events[0].Name != "last" {
		t.Fatal("giao dịch thành công phải được commit, chỉ giữ sự kiện cuối")
	}
}

func TestComputeCommitMatchesPython(t *testing.T) {
	// Cùng vector với test_vector_matches_go trong tests/test_units.py (TestCommitment).
	got := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)
	const want = "cbb6bef131f0adf80dd5a53b9d458a0ea9ac09900675af50479834b432be790a"
	if got != want {
		t.Fatalf("commit=%s want=%s", got, want)
	}
}

func TestRecordBallotAndVerify(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	c := &testCC{}

	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}
	if err := c.RecordBallot(officer, testPseudoID, commit); err != nil {
		t.Fatal(err)
	}
	// Public state không được chứa pred/conf/imageSha256.
	rawPub := st.state["ballotcommit:"+commit]
	if strings.Contains(string(rawPub), "valid") || strings.Contains(string(rawPub), testImageSHA) {
		t.Fatal("public state lộ pred/conf/imageSha256")
	}
	ok, err := c.VerifyBallot(officer, testPseudoID)
	if err != nil || !ok {
		t.Fatalf("verify = %v, %v", ok, err)
	}
	ok, err = c.VerifyBallot(supervisor, testPseudoID)
	if err != nil || !ok {
		t.Fatalf("supervisor verify = %v, %v", ok, err)
	}
}

func TestRecordBallotRejectsCommitMismatch(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &testCC{}
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}
	wrongCommit := computeCommit([]byte(testSalt), testPseudoID, "blank", 0.9823, testImageSHA)
	if err := c.RecordBallot(officer, testPseudoID, wrongCommit); err == nil {
		t.Fatal("commit không khớp phải bị từ chối")
	}
	if len(st.state) != 0 || len(st.private) != 0 {
		t.Fatal("không được ghi gì khi commit sai")
	}
}

func TestRecordBallotRejectsWrongRole(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}

	// Cùng MSP (Org2), khác role nghiệp vụ -> vẫn phải bị từ chối (AC-01.9).
	noRole := ctxAs(st, mspCountingBoard, "")
	if err := c.RecordBallot(noRole, testPseudoID, commit); err == nil {
		t.Fatal("thiếu role phải bị từ chối dù đúng MSP")
	}
	supervisorWrongOp := ctxAs(st, mspSupervisor, roleSupervisor)
	if err := c.RecordBallot(supervisorWrongOp, testPseudoID, commit); err == nil {
		t.Fatal("supervisor không được ghi phiếu")
	}
}

func TestRecordBallotReplayRejected(t *testing.T) {
	// Gửi lại đúng y hệt một giao dịch đã thành công (retry mạng) phải bị từ chối, không ghi đè im lặng.
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &testCC{}
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}
	if err := c.RecordBallot(officer, testPseudoID, commit); err != nil {
		t.Fatal(err)
	}
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}
	if err := c.RecordBallot(officer, testPseudoID, commit); err == nil {
		t.Fatal("replay (gửi lại đúng giao dịch cũ) phải bị từ chối")
	}
}

func TestRecordBallotRejectsMissingOrMalformedTransient(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &testCC{}
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)

	st.transient = map[string][]byte{"salt": []byte(testSalt)} // thiếu "record"
	if err := c.RecordBallot(officer, testPseudoID, commit); err == nil {
		t.Fatal("thiếu transient 'record' phải bị từ chối")
	}
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": []byte("{không phải json")}
	if err := c.RecordBallot(officer, testPseudoID, commit); err == nil {
		t.Fatal("record JSON hỏng phải bị từ chối")
	}
}

func TestRecordBallotRejectsBadSalt(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &testCC{}
	rec := recordJSON("valid", "0.9823", testImageSHA)

	st.transient = map[string][]byte{"salt": []byte(""), "record": rec}
	commitEmpty := computeCommit([]byte(""), testPseudoID, "valid", 0.9823, testImageSHA)
	if err := c.RecordBallot(officer, testPseudoID, commitEmpty); err == nil {
		t.Fatal("salt rỗng phải bị từ chối")
	}
	short := strings.Repeat("k", saltSize-1)
	st.transient = map[string][]byte{"salt": []byte(short), "record": rec}
	commitShort := computeCommit([]byte(short), testPseudoID, "valid", 0.9823, testImageSHA)
	if err := c.RecordBallot(officer, testPseudoID, commitShort); err == nil {
		t.Fatal("salt sai độ dài phải bị từ chối")
	}
}

func TestVerifyBallotRejectsUnauthorizedAccess(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &testCC{}
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}
	if err := c.RecordBallot(officer, testPseudoID, commit); err != nil {
		t.Fatal(err)
	}
	// Org1 (ban tổ chức) không có role counting_officer/supervisor -> không được đọc private data.
	commission := ctxAs(st, mspCommission, "")
	if ok, err := c.VerifyBallot(commission, testPseudoID); err == nil || ok {
		t.Fatal("Org1 không được xác minh/đọc private data")
	}
}

func TestRegisterExpectedBallotsRejectsAfterLock(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	refs := setupLockedSet(t, st, c, "set-locked", 1)
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	more, _ := json.Marshal(refs)
	if err := c.RegisterExpectedBallots(officer, "set-locked", string(more)); err == nil {
		t.Fatal("đăng ký thêm vào tập đã khóa phải bị từ chối")
	}
}

func TestRegisterExpectedBallotsRejectsWrongRole(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit})
	if err := c.RegisterExpectedBallots(supervisor, "set-y", string(refsJSON)); err == nil {
		t.Fatal("supervisor không được tự đăng ký expected set")
	}
}

func TestCommitBatchSingleBallot(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	setupLockedSet(t, st, c, "set-single", 1)
	if err := c.CommitBatch(officer, "batch-single", "set-single"); err != nil {
		t.Fatal(err)
	}
	ok, err := c.VerifyBatch(officer, "batch-single")
	if err != nil || !ok {
		t.Fatalf("verify = %v, %v", ok, err)
	}
}

func TestRecordBallotDuplicatePseudoIDRejected(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &testCC{}
	commit1 := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9823, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(testSalt), "record": recordJSON("valid", "0.9823", testImageSHA)}
	if err := c.RecordBallot(officer, testPseudoID, commit1); err != nil {
		t.Fatal(err)
	}
	salt2 := strings.Repeat("j", saltSize)
	commit2 := computeCommit([]byte(salt2), testPseudoID, "blank", 0.5000, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(salt2), "record": recordJSON("blank", "0.5000", testImageSHA)}
	if err := c.RecordBallot(officer, testPseudoID, commit2); err == nil {
		t.Fatal("tái sử dụng pseudoID phải bị từ chối")
	}
}

func setupLockedSet(t *testing.T, st *txState, c *testCC, setID string, n int) []string {
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	var refs []string
	for i := 0; i < n; i++ {
		tag := setID + "-" + string(rune('a'+i))
		h := sha256.Sum256([]byte(tag))
		pseudoID := hex.EncodeToString(h[:pseudoIDSize])
		saltH := sha256.Sum256([]byte("salt-" + tag))
		salt := string(saltH[:])[:saltSize]
		commit := computeCommit([]byte(salt), pseudoID, "valid", 0.9000, testImageSHA)
		st.transient = map[string][]byte{"salt": []byte(salt), "record": recordJSON("valid", "0.9000", testImageSHA)}
		if err := c.RecordBallot(officer, pseudoID, commit); err != nil {
			t.Fatal(err)
		}
		refs = append(refs, commit)
	}
	refsJSON, _ := json.Marshal(refs)
	if err := c.RegisterExpectedBallots(officer, setID, string(refsJSON)); err != nil {
		t.Fatal(err)
	}
	if err := c.LockExpectedSet(supervisor, setID); err != nil {
		t.Fatal(err)
	}
	return refs
}

func TestCommitBatchHappyPath(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	refs := setupLockedSet(t, st, c, "set-1", 3)

	if err := c.CommitBatch(officer, "batch-1", "set-1"); err != nil {
		t.Fatal(err)
	}
	ok, err := c.VerifyBatch(officer, "batch-1")
	if err != nil || !ok {
		t.Fatalf("verify = %v, %v", ok, err)
	}
	_ = refs
}

func TestCommitBatchIdempotentRetry(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	setupLockedSet(t, st, c, "set-1", 2)
	if err := c.CommitBatch(officer, "batch-1", "set-1"); err != nil {
		t.Fatal(err)
	}
	if err := c.CommitBatch(officer, "batch-1", "set-1"); err != nil {
		t.Fatal("retry cùng setID phải thành công, không lỗi:", err)
	}
}

func TestCommitBatchConflictingBatchIDRejected(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	setupLockedSet(t, st, c, "set-1", 1)
	setupLockedSet(t, st, c, "set-2", 1)
	if err := c.CommitBatch(officer, "batch-1", "set-1"); err != nil {
		t.Fatal(err)
	}
	if err := c.CommitBatch(officer, "batch-1", "set-2"); err == nil {
		t.Fatal("batchID trùng nhưng khác setID phải bị từ chối")
	}
}

func TestCommitBatchRejectsMissingLedgerRecord(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	fakeCommit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{fakeCommit})
	if err := c.RegisterExpectedBallots(officer, "set-ghost", string(refsJSON)); err != nil {
		t.Fatal(err)
	}
	if err := c.LockExpectedSet(supervisor, "set-ghost"); err != nil {
		t.Fatal(err)
	}
	if err := c.CommitBatch(officer, "batch-ghost", "set-ghost"); err == nil {
		t.Fatal("ref chưa có bản ghi thật trên sổ cái phải bị từ chối")
	}
	if st.state["batch:batch-ghost"] != nil {
		t.Fatal("không được ghi batch khi thiếu bản ghi")
	}
}

func TestRegisterExpectedBallotsRejectsDuplicateRef(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit, commit})
	if err := c.RegisterExpectedBallots(officer, "set-dup", string(refsJSON)); err == nil {
		t.Fatal("ref trùng trong cùng lần đăng ký phải bị từ chối")
	}
}

func TestLockExpectedSetRejectsWrongRole(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit})
	if err := c.RegisterExpectedBallots(officer, "set-x", string(refsJSON)); err != nil {
		t.Fatal(err)
	}
	if err := c.LockExpectedSet(officer, "set-x"); err == nil {
		t.Fatal("counting officer không được khóa tập (chỉ supervisor)")
	}
}

func TestAttestEmptySetAndCommit(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	if err := c.AttestEmptySet(supervisor, "set-empty"); err != nil {
		t.Fatal(err)
	}
	if err := c.CommitBatch(officer, "batch-empty", "set-empty"); err != nil {
		t.Fatal(err)
	}
	ok, err := c.VerifyBatch(officer, "batch-empty")
	if err != nil || !ok {
		t.Fatalf("verify lô rỗng = %v, %v", ok, err)
	}
}

func TestCommitBatchRejectsUnattestedEmptySet(t *testing.T) {
	// Không thể có set LOCKED rỗng mà không qua AttestEmptySet (LockExpectedSet đã chặn refs rỗng),
	// nhưng CommitBatch tự nó cũng phải kiểm tra cờ Attested độc lập — kiểm tra phòng thủ ở đây
	// bằng cách build trực tiếp state giả lập một set LOCKED rỗng không có cờ Attested.
	st := newLedger()
	c := &testCC{}
	b, _ := json.Marshal(ExpectedSetRecord{SetID: "set-bad", Status: setLocked, Attested: false})
	st.state["expectedset:set-bad"] = b
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	if err := c.CommitBatch(officer, "batch-bad", "set-bad"); err == nil {
		t.Fatal("set rỗng chưa Attested phải bị từ chối")
	}
}

func TestRecordModelAnchorUnchanged(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	commission := ctxAs(st, mspCommission, "")
	sha := strings.Repeat("ab", 32)
	if err := c.RecordModelAnchor(commission, sha, sha); err != nil {
		t.Fatal(err)
	}
	if err := c.RecordModelAnchor(commission, sha, sha); err == nil {
		t.Fatal("ghi đè model anchor phải bị từ chối")
	}
}

func TestCommitBatchVariousSizes(t *testing.T) {
	for _, n := range []int{2, 4, 6} {
		n := n
		t.Run(strconv.Itoa(n), func(t *testing.T) {
			st := newLedger()
			c := &testCC{}
			officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
			setupLockedSet(t, st, c, "set-size-"+strconv.Itoa(n), n)
			bid := "batch-size-" + strconv.Itoa(n)
			if err := c.CommitBatch(officer, bid, "set-size-"+strconv.Itoa(n)); err != nil {
				t.Fatal(err)
			}
			ok, err := c.VerifyBatch(officer, bid)
			if err != nil || !ok {
				t.Fatalf("verify n=%d = %v, %v", n, ok, err)
			}
		})
	}
}

func TestLockExpectedSetRejectsSameIdentityAsRegistrar(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	// Cùng một định danh (id ép giống nhau) nhưng mượn vai trò counting_officer để đăng ký,
	// rồi supervisor để khóa — PM-04: người khóa phải khác người đăng ký.
	registrar := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "same-person")
	locker := ctxAsID(st, mspSupervisor, roleSupervisor, "same-person")
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit})
	if err := c.RegisterExpectedBallots(registrar, "set-same-id", string(refsJSON)); err != nil {
		t.Fatal(err)
	}
	if err := c.LockExpectedSet(locker, "set-same-id"); err == nil {
		t.Fatal("người khóa trùng định danh người đăng ký phải bị từ chối")
	}
}

func TestAuditEventsEmittedForStateChanges(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	setupLockedSet(t, st, c, "set-audit", 1) // RecordBallot + RegisterExpectedBallots + LockExpectedSet
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	if err := c.CommitBatch(officer, "batch-audit", "set-audit"); err != nil {
		t.Fatal(err)
	}
	want := map[string]bool{
		"ballot.audit.RecordBallot": false, "ballot.audit.RegisterExpectedBallots": false,
		"ballot.audit.LockExpectedSet": false, "ballot.audit.CommitBatch": false,
	}
	for _, ev := range st.events {
		if _, ok := want[ev.Name]; ok {
			want[ev.Name] = true
			var payload map[string]string
			if err := json.Unmarshal(ev.Payload, &payload); err != nil {
				t.Fatalf("event %s payload không phải JSON hợp lệ: %v", ev.Name, err)
			}
			if payload["txId"] == "" || payload["ts"] == "" || payload["action"] == "" {
				t.Fatalf("event %s thiếu trường bắt buộc: %+v", ev.Name, payload)
			}
		}
	}
	for name, seen := range want {
		if !seen {
			t.Fatalf("thiếu audit event %s", name)
		}
	}
}

func TestProposeSupersedeExpectedSetHappyPath(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	setupLockedSet(t, st, c, "set-old", 1)

	h := sha256.Sum256([]byte("set-new-a"))
	pseudoID := hex.EncodeToString(h[:pseudoIDSize])
	saltH := sha256.Sum256([]byte("salt-set-new-a"))
	salt := string(saltH[:])[:saltSize]
	newCommit := computeCommit([]byte(salt), pseudoID, "valid", 0.9000, testImageSHA)
	st.transient = map[string][]byte{"salt": []byte(salt), "record": recordJSON("valid", "0.9000", testImageSHA)}
	if err := c.RecordBallot(officer, pseudoID, newCommit); err != nil {
		t.Fatal(err)
	}
	refsJSON, _ := json.Marshal([]string{newCommit})
	if err := c.ProposeSupersedeExpectedSet(officer, "set-old", "set-new", string(refsJSON), "sửa sai: nhầm lô"); err != nil {
		t.Fatal(err)
	}

	var old ExpectedSetRecord
	if err := json.Unmarshal(st.state["expectedset:set-old"], &old); err != nil {
		t.Fatal(err)
	}
	if old.Status != setSuperseded {
		t.Fatalf("tập cũ phải SUPERSEDED, còn %q", old.Status)
	}
	if len(old.Refs) != 1 {
		t.Fatal("refs của tập cũ không được bị xóa")
	}
	var newRec ExpectedSetRecord
	if err := json.Unmarshal(st.state["expectedset:set-new"], &newRec); err != nil {
		t.Fatal(err)
	}
	if newRec.Status != setOpen || newRec.Supersedes != "set-old" || newRec.Reason == "" {
		t.Fatalf("tập mới không đúng: %+v", newRec)
	}

	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	if err := c.LockExpectedSet(supervisor, "set-new"); err != nil {
		t.Fatal(err)
	}
	if err := c.CommitBatch(officer, "batch-new", "set-new"); err != nil {
		t.Fatal(err)
	}
}

func TestProposeSupersedeExpectedSetRejectsAfterCommit(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	setupLockedSet(t, st, c, "set-committed", 1)
	if err := c.CommitBatch(officer, "batch-committed", "set-committed"); err != nil {
		t.Fatal(err)
	}
	refsJSON, _ := json.Marshal([]string{computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)})
	if err := c.ProposeSupersedeExpectedSet(officer, "set-committed", "set-committed-v2", string(refsJSON), "lý do"); err == nil {
		t.Fatal("supersede một tập đã commit lô phải bị từ chối")
	}
}

func TestProposeSupersedeExpectedSetRejectsEmptyReason(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	setupLockedSet(t, st, c, "set-noreason", 1)
	refsJSON, _ := json.Marshal([]string{computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)})
	if err := c.ProposeSupersedeExpectedSet(officer, "set-noreason", "set-noreason-v2", string(refsJSON), ""); err == nil {
		t.Fatal("thiếu reason phải bị từ chối")
	}
}
