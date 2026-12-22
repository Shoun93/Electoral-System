package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"go/ast"
	"go/parser"
	"go/printer"
	"go/token"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"testing"
	"time"

	"ballot/merkle"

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

func (s fakeStub) GetState(k string) ([]byte, error) { return s.st.state[k], nil }
func (s fakeStub) GetPrivateData(coll, k string) ([]byte, error) {
	if coll != "BallotPrivate" {
		return nil, errors.New("collection không tồn tại: " + coll)
	}
	return s.st.private[k], nil
}
func (s fakeStub) GetTransient() (map[string][]byte, error) { return s.st.transient, nil }
func (s fakeStub) PutState(k string, v []byte) error {
	s.st.tx.puts++
	s.st.tx.state[k] = v
	return nil
}
func (s fakeStub) PutPrivateData(coll, k string, v []byte) error {
	if coll != "BallotPrivate" {
		return errors.New("collection không tồn tại: " + coll)
	}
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
	st, c, officer := b01Ledger()
	setupLockedSet(t, st, c, "set-single", 1)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-single", "set-single") })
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
	commit2 := computeCommit([]byte(salt2), testPseudoID, "blank", 0.5000, imageOf("khác"))
	st.transient = map[string][]byte{"salt": []byte(salt2), "record": recordJSON("blank", "0.5000", imageOf("khác"))}
	if err := c.RecordBallot(officer, testPseudoID, commit2); err == nil {
		t.Fatal("tái sử dụng pseudoID phải bị từ chối")
	}
}

// imageOf: hash ảnh giả lập, khác nhau cho mỗi tag.
func imageOf(tag string) string {
	h := sha256.Sum256([]byte("image-" + tag))
	return hex.EncodeToString(h[:])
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
		image := imageOf(tag)
		commit := computeCommit([]byte(salt), pseudoID, "valid", 0.9000, image)
		st.transient = map[string][]byte{"salt": []byte(salt), "record": recordJSON("valid", "0.9000", image)}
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
	st, c, officer := b01Ledger()
	setupLockedSet(t, st, c, "set-1", 3)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-1", "set-1") })
	if ok, err := c.VerifyBatch(officer, "batch-1"); ok || err == nil || !strings.Contains(err.Error(), "không có lô") {
		t.Fatalf("VerifyBatch phải báo không có lô: %v, %v", ok, err)
	}
}

func TestCommitBatchIdempotentRetry(t *testing.T) {
	st, c, officer := b01Ledger()
	legacyBatch(t, st, "batch-1", "set-1", setupLockedSet(t, st, c, "set-1", 2))
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-1", "set-1") })
}

func TestCommitBatchConflictingBatchIDRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	legacyBatch(t, st, "batch-1", "set-1", setupLockedSet(t, st, c, "set-1", 1))
	setupLockedSet(t, st, c, "set-2", 1)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-1", "set-2") })
}

func TestCommitBatchRejectsMissingLedgerRecord(t *testing.T) {
	st, c, officer := b01Ledger()
	must(t, c.RegisterExpectedBallots(officer, "set-ghost", refsArg(baseBallot().commitment())))
	must(t, c.LockExpectedSet(ctxAs(st, mspSupervisor, roleSupervisor), "set-ghost"))
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-ghost", "set-ghost") })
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
	st, c, officer := b01Ledger()
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	mustBeDisabled(t, st, func() error { return c.AttestEmptySet(supervisor, "set-empty") })
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-empty", "set-empty") })
}

func TestCommitBatchRejectsUnattestedEmptySet(t *testing.T) {
	// Không thể có set LOCKED rỗng mà không qua AttestEmptySet (LockExpectedSet đã chặn refs rỗng),
	// nên build trực tiếp state giả lập một set LOCKED rỗng không có cờ Attested.
	st, c, officer := b01Ledger()
	putState(t, st, "expectedset:set-bad", ExpectedSetRecord{SetID: "set-bad", Status: setLocked, Attested: false})
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-bad", "set-bad") })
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
		t.Run(strconv.Itoa(n), func(t *testing.T) {
			st, c, officer := b01Ledger()
			setupLockedSet(t, st, c, "set-size", n)
			mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-size", "set-size") })
		})
	}
}

// TestVerifyBatchUnchanged: CommitBatch đang tắt nên lô được ghi thẳng vào sổ cái, để VerifyBatch vẫn được kiểm.
func TestVerifyBatchUnchanged(t *testing.T) {
	for _, n := range []int{0, 1, 2, 3, 6} {
		t.Run(strconv.Itoa(n), func(t *testing.T) {
			st, c, officer := b01Ledger()
			var refs []string
			if n == 0 {
				putState(t, st, "expectedset:S", ExpectedSetRecord{SetID: "S", Status: setLocked, Attested: true})
			} else {
				refs = setupLockedSet(t, st, c, "S", n)
			}
			good := legacyBatch(t, st, "L", "S", refs)
			verify := func(want bool, why string) {
				t.Helper()
				if ok, err := c.VerifyBatch(officer, "L"); err != nil || ok != want {
					t.Errorf("%s: verify = %v, %v", why, ok, err)
				}
			}
			verify(true, "lô đúng")
			bad := good
			bad.Root = imageOf("root sai")
			putState(t, st, "batch:L", bad)
			verify(false, "root sai")
			bad = good
			bad.Count++
			putState(t, st, "batch:L", bad)
			verify(false, "count sai")
			putState(t, st, "batch:L", good)
			if n > 0 {
				delete(st.state, "ballotcommit:"+refs[n-1])
				verify(false, "thiếu một phiếu")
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
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, "batch-audit", "set-audit") })
	want := map[string]bool{
		"ballot.audit.RecordBallot": false, "ballot.audit.RegisterExpectedBallots": false,
		"ballot.audit.LockExpectedSet": false,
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
	st, c, officer := b01Ledger()
	setupLockedSet(t, st, c, "set-old", 1)
	corrected := baseBallot()
	must(t, corrected.send(st, c, officer))
	mustBeDisabled(t, st, func() error {
		return c.ProposeSupersedeExpectedSet(officer, "set-old", "set-new", refsArg(corrected.commitment()), "sửa sai: nhầm lô")
	})
}

func TestProposeSupersedeExpectedSetRejectsAfterCommit(t *testing.T) {
	st, c, officer := b01Ledger()
	legacyBatch(t, st, "batch-committed", "set-committed", setupLockedSet(t, st, c, "set-committed", 1))
	mustBeDisabled(t, st, func() error {
		return c.ProposeSupersedeExpectedSet(officer, "set-committed", "set-committed-v2", refsArg(baseBallot().commitment()), "lý do")
	})
}

func TestProposeSupersedeExpectedSetRejectsEmptyReason(t *testing.T) {
	st, c, officer := b01Ledger()
	setupLockedSet(t, st, c, "set-noreason", 1)
	mustBeDisabled(t, st, func() error {
		return c.ProposeSupersedeExpectedSet(officer, "set-noreason", "set-noreason-v2", refsArg(baseBallot().commitment()), "")
	})
}

// ---- B01: một commitment thuộc tối đa một tập, ảnh khai báo trùng bị từ chối (A-AC-06, A-AC-07, DN-AC-1..4) ----

// ballot: một lời gọi RecordBallot. commit rỗng nghĩa là tính đúng từ các trường còn lại.
type ballot struct{ pseudoID, pred, conf, image, salt, commit string }

func (b ballot) commitment() string {
	if b.commit != "" {
		return b.commit
	}
	conf, _ := strconv.ParseFloat(b.conf, 64)
	return computeCommit([]byte(b.salt), b.pseudoID, b.pred, conf, b.image)
}

func (b ballot) send(st *txState, c *testCC, ctx txCtx) error {
	st.transient = map[string][]byte{"salt": []byte(b.salt), "record": recordJSON(b.pred, b.conf, b.image)}
	return c.RecordBallot(ctx, b.pseudoID, b.commitment())
}

func baseBallot() ballot {
	return ballot{pseudoID: testPseudoID, pred: "multi_mark", conf: "0.9371", image: testImageSHA, salt: testSalt}
}

func refsArg(refs ...string) string {
	b, _ := json.Marshal(refs)
	return string(b)
}

func mixedCase(v string) string {
	i := strings.IndexAny(v, "abcdef")
	return v[:i] + strings.ToUpper(v[i:i+1]) + v[i+1:]
}

// ledgerCopy: ảnh chụp dữ liệu đã commit, để chứng minh một lời gọi bị từ chối không đổi gì.
func ledgerCopy(st *txState) [3]interface{} {
	state, private := map[string]string{}, map[string]string{}
	for k, v := range st.state {
		state[k] = string(v)
	}
	for k, v := range st.private {
		private[k] = string(v)
	}
	return [3]interface{}{state, private, len(st.events)}
}

// mustReject: lời gọi phải bị từ chối, không thử ghi lần nào và không đổi sổ cái (DN-AC-2).
func mustReject(t *testing.T, st *txState, call func() error) error {
	t.Helper()
	before := ledgerCopy(st)
	err := call()
	if err == nil {
		t.Fatal("phải bị từ chối")
	}
	if n := st.tx.puts + st.tx.privPuts + st.tx.setEvents; n != 0 {
		t.Errorf("giao dịch bị từ chối vẫn thử ghi %d lần (%v)", n, err)
	}
	if !reflect.DeepEqual(before, ledgerCopy(st)) {
		t.Error("giao dịch bị từ chối đã đổi sổ cái")
	}
	return err
}

func must(t *testing.T, err error) {
	t.Helper()
	if err != nil {
		t.Fatal(err)
	}
}

func b01Ledger() (*txState, *testCC, *contractapi.TransactionContext) {
	st := newLedger()
	return st, &testCC{}, ctxAs(st, mspCountingBoard, roleCountingOfficer)
}

func TestDUP01ReplayRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	must(t, baseBallot().send(st, c, officer))
	mustReject(t, st, func() error { return baseBallot().send(st, c, officer) })
}

func TestDUP02DeclaredImageDuplicateRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	must(t, baseBallot().send(st, c, officer))
	if string(st.private["imgidx:"+testImageSHA]) != `"`+testPseudoID+`"` {
		t.Fatalf("imgidx phải nằm trong BallotPrivate và trỏ tới pseudoID: %q", st.private["imgidx:"+testImageSHA])
	}
	again := baseBallot()
	again.pseudoID, again.salt = strings.Repeat("ef", pseudoIDSize), strings.Repeat("j", saltSize)
	mustReject(t, st, func() error { return again.send(st, c, officer) })

	other := again
	other.image = imageOf("ảnh khác")
	must(t, other.send(st, c, officer))
}

func TestDUP03RefInSecondSetRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(ref)))
	must(t, c.LockExpectedSet(ctxAs(st, mspSupervisor, roleSupervisor), "set-a"))
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, "set-b", refsArg(ref)) })
	if string(st.state["refowner:"+ref]) != `"set-a"` || st.state["expectedset:set-b"] != nil {
		t.Fatal("refowner phải vẫn là set-a và set-b không được tạo")
	}
	must(t, c.RegisterExpectedBallots(officer, "set-b", refsArg(imageOf("ref khác"))))
}

func TestDUP05aDUP13OtherCaseIsAFormatError(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(ref)))
	for _, v := range []string{strings.ToUpper(ref), mixedCase(ref)} {
		err := mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, "set-b", refsArg(v)) })
		if !strings.Contains(err.Error(), "ref phải là hex") {
			t.Errorf("phải là lỗi định dạng: %v", err)
		}
		if st.state["refowner:"+v] != nil {
			t.Error("không được có khóa cho cách viết khác")
		}
	}
	if string(st.state["refowner:"+ref]) != `"set-a"` {
		t.Error("refowner phải vẫn là set-a")
	}
}

func TestDUP11RefOwnedByOpenSetRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(ref)))
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, "set-b", refsArg(ref)) })
}

func TestDUP12SameRefTwiceInOneRequest(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, "set-b", refsArg(ref, ref)) })
	if len(st.state) != 0 {
		t.Fatal("không khóa nào được ghi")
	}
}

func TestIMG01ImageHashNeverPublic(t *testing.T) {
	st, c, officer := b01Ledger()
	b := baseBallot()
	must(t, b.send(st, c, officer))
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(b.commitment())))
	for _, text := range publicTexts(st) {
		if strings.Contains(strings.ToLower(text), testImageSHA) {
			t.Fatalf("hash ảnh lộ ra dữ liệu công khai: %s", text)
		}
	}
}

// publicTexts: mọi khóa, giá trị public state và mọi sự kiện.
func publicTexts(st *txState) (out []string) {
	for k, v := range st.state {
		out = append(out, k, string(v))
	}
	for _, e := range st.events {
		out = append(out, e.Name, string(e.Payload))
	}
	return out
}

func TestIMG02RejectedPseudoIDLeavesNoImageIndex(t *testing.T) {
	st, c, officer := b01Ledger()
	must(t, baseBallot().send(st, c, officer))
	b := baseBallot()
	b.image, b.salt = imageOf("H2"), strings.Repeat("j", saltSize)
	mustReject(t, st, func() error { return b.send(st, c, officer) })
	if st.private["imgidx:"+b.image] != nil {
		t.Fatal("không được để lại imgidx cho ảnh mới")
	}
}

func TestDN01UppercaseHexRejectedForEveryField(t *testing.T) {
	sha := baseBallot().commitment()
	for name, spell := range map[string]func(string) string{"hoa": strings.ToUpper, "lẫn": mixedCase} {
		st, c, officer := b01Ledger()
		commission := ctxAs(st, mspCommission, "")
		pseudo, image, commit := baseBallot(), baseBallot(), baseBallot()
		// Commit tính trên chính chữ hoa: chỉ kiểm tra định dạng mới từ chối được.
		pseudo.pseudoID, image.image, commit.commit = spell(testPseudoID), spell(testImageSHA), spell(sha)
		for field, call := range map[string]func() error{
			"ref":         func() error { return c.RegisterExpectedBallots(officer, "set-a", refsArg(spell(sha))) },
			"pseudoID":    func() error { return pseudo.send(st, c, officer) },
			"imageSha256": func() error { return image.send(st, c, officer) },
			"commit":      func() error { return commit.send(st, c, officer) },
			"modelSHA":    func() error { return c.RecordModelAnchor(commission, spell(sha), sha) },
			"manifestSHA": func() error { return c.RecordModelAnchor(commission, sha, spell(sha)) },
		} {
			t.Run(field+"/"+name, func(t *testing.T) {
				if err := mustReject(t, st, call); !strings.Contains(err.Error(), field+" phải là hex") {
					t.Errorf("phải là lỗi định dạng của %s: %v", field, err)
				}
			})
		}
	}
}

func TestDN02RejectedCallsAttemptNoWrite(t *testing.T) {
	st, c, officer := b01Ledger()
	supervisor, commission := ctxAs(st, mspSupervisor, roleSupervisor), ctxAs(st, mspCommission, "")
	recorded := baseBallot()
	must(t, recorded.send(st, c, officer))
	if st.tx.puts == 0 || st.tx.privPuts == 0 || st.tx.setEvents == 0 {
		t.Fatalf("đối chứng: lời gọi được chấp nhận phải có ghi: %+v", st.tx)
	}
	own, foreign, fresh := imageOf("ref own"), imageOf("ref foreign"), imageOf("ref fresh")
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(own)))
	must(t, c.RegisterExpectedBallots(officer, "set-b", refsArg(foreign)))
	must(t, c.RegisterExpectedBallots(officer, "set-locked", refsArg(imageOf("ref locked"))))
	must(t, c.LockExpectedSet(supervisor, "set-locked"))
	must(t, c.RecordModelAnchor(commission, own, own))

	register := func(ctx txCtx, set string, refs ...string) func() error {
		return func() error { return c.RegisterExpectedBallots(ctx, set, refsArg(refs...)) }
	}
	valid := ballot{strings.Repeat("ef", pseudoIDSize), "blank", "0.5000", imageOf("mới"), strings.Repeat("j", saltSize), ""}
	record := func(change func(*ballot)) func() error {
		b := valid
		change(&b)
		return func() error { return b.send(st, c, officer) }
	}
	raw := func(record []byte) func() error {
		return func() error {
			st.transient = map[string][]byte{"salt": []byte(valid.salt)}
			if record != nil {
				st.transient["record"] = record
			}
			return c.RecordBallot(officer, valid.pseudoID, valid.commitment())
		}
	}
	for _, tc := range []struct {
		name string
		call func() error
	}{
		{"register/sai role", register(supervisor, "set-a", fresh)},
		{"register/danh sách rỗng", register(officer, "set-a")},
		{"register/ref chữ hoa", register(officer, "set-a", strings.ToUpper(fresh))},
		{"register/ref lặp trong yêu cầu", register(officer, "set-a", fresh, fresh)},
		{"register/ref đã có trong tập", register(officer, "set-a", own)},
		{"register/ref của tập khác", register(officer, "set-a", foreign)},
		{"register/ref cuối của tập khác", register(officer, "set-a", fresh, foreign)},
		{"register/ref cuối đã có trong tập", register(officer, "set-a", fresh, own)},
		{"register/tập mới, ref cuối của tập khác", register(officer, "set-new", fresh, foreign)},
		{"register/tập đã khóa", register(officer, "set-locked", fresh)},
		{"record/sai role", func() error { return valid.send(st, c, supervisor) }},
		{"record/salt ngắn", record(func(b *ballot) { b.salt = b.salt[1:] })},
		{"record/thiếu record", raw(nil)},
		{"record/record hỏng", raw([]byte("{hỏng"))},
		{"record/nhãn lạ", record(func(b *ballot) { b.pred = "zz_label" })},
		{"record/conf ngoài khoảng", record(func(b *ballot) { b.conf = "7.7777" })},
		{"record/pseudoID chữ hoa", record(func(b *ballot) { b.pseudoID = strings.ToUpper(b.pseudoID) })},
		{"record/commit chữ hoa", record(func(b *ballot) { b.commit = strings.ToUpper(b.commitment()) })},
		{"record/ảnh chữ hoa", record(func(b *ballot) { b.image = strings.ToUpper(b.image) })},
		{"record/ảnh 31 byte", record(func(b *ballot) { b.image = b.image[2:] })},
		{"record/commit không khớp", record(func(b *ballot) { b.commit = fresh })},
		{"record/gửi lại nguyên phiếu", func() error { return recorded.send(st, c, officer) }},
		{"record/pseudoID đã có", record(func(b *ballot) { b.pseudoID = recorded.pseudoID })},
		{"record/ảnh đã có", record(func(b *ballot) { b.image = recorded.image })},
		{"model/sai MSP", func() error { return c.RecordModelAnchor(officer, fresh, fresh) }},
		{"model/chữ hoa", func() error { return c.RecordModelAnchor(commission, strings.ToUpper(fresh), fresh) }},
		{"model/đã có", func() error { return c.RecordModelAnchor(commission, own, own) }},
	} {
		t.Run(tc.name, func(t *testing.T) { mustReject(t, st, tc.call) })
	}
	t.Run("record/chỉ commit đã có", func(t *testing.T) { // pseudoID và ảnh mới: chỉ khóa công khai chặn được
		key := "ballotcommit:" + valid.commitment()
		st.state[key] = []byte("{}")
		defer delete(st.state, key)
		mustReject(t, st, record(func(*ballot) {}))
	})
	must(t, valid.send(st, c, officer)) // phiếu gốc hợp lệ: mỗi ca ở trên bị từ chối vì đúng thay đổi của nó
}

func TestDN03NoSecretInErrorsEventsOrPublicState(t *testing.T) {
	st, c, officer := b01Ledger()
	good := baseBallot()
	must(t, good.send(st, c, officer))
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(good.commitment())))

	texts := map[string]string{}
	reject := func(name string, change func(*ballot)) {
		b := good
		b.pseudoID, b.image = strings.Repeat("ef", pseudoIDSize), imageOf("DN-03")
		change(&b)
		err := b.send(st, c, officer)
		if err == nil {
			t.Fatalf("%s phải bị từ chối", name)
		}
		texts[name] = err.Error()
	}
	reject("nhãn lạ", func(b *ballot) { b.pred = "zz_label" })
	reject("conf ngoài khoảng", func(b *ballot) { b.conf = "7.7777" })
	reject("ảnh chữ hoa", func(b *ballot) { b.image = strings.ToUpper(testImageSHA) })
	reject("ảnh ngắn", func(b *ballot) { b.image = b.image[2:] })
	reject("salt ngắn", func(b *ballot) { b.salt = b.salt[1:] })
	reject("commit không khớp", func(b *ballot) { b.commit = imageOf("sai") })
	reject("pseudoID chữ hoa", func(b *ballot) { b.pseudoID = strings.ToUpper(b.pseudoID) })
	reject("pseudoID đã có", func(b *ballot) { b.pseudoID = good.pseudoID })
	reject("ảnh đã có", func(b *ballot) { b.image = good.image })
	reject("commit đã có", func(b *ballot) { *b = good })
	st.transient = map[string][]byte{"salt": []byte(good.salt), "record": []byte(`{"pred":"multi_mark","conf":0.9371}`)}
	if err := c.RecordBallot(officer, good.pseudoID, good.commitment()); err != nil {
		texts["record sai kiểu"] = err.Error()
	} else {
		t.Fatal("record sai kiểu phải bị từ chối")
	}
	for i, text := range publicTexts(st) {
		texts["công khai "+strconv.Itoa(i)] = text
	}
	for name, text := range texts {
		for _, secret := range []string{testImageSHA, imageOf("DN-03"), testSalt[1:], hex.EncodeToString([]byte(testSalt[1:])),
			"multi_mark", "0.9371", "zz_label", "7.7777", testPseudoID, strings.Repeat("ef", pseudoIDSize)} {
			if strings.Contains(strings.ToLower(text), strings.ToLower(secret)) {
				t.Errorf("%s lộ %q: %s", name, secret, text)
			}
		}
	}
}

func TestDN04DuplicateErrorsTellWhichSet(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, "set-a", refsArg(ref)))
	message := func(set string) string {
		err := mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, set, refsArg(ref)) })
		return strings.ReplaceAll(strings.ReplaceAll(err.Error(), "set-a", ""), "set-b", "")
	}
	same, other := message("set-a"), message("set-b")
	if same == other {
		t.Fatalf("hai lỗi phải khác nhau: %q", same)
	}
	if !strings.Contains(other, "tập khác") {
		t.Fatalf("lỗi phải nói ref thuộc tập khác: %q", other)
	}
}

// ---- B03-FC: đóng lô, xác nhận tập rỗng và supersede bị tắt cho đến B03 (A-AC-23, T-DCF-*) ----

const disabledText = "DISABLED_PENDING_B03_Q04"

func mustBeDisabled(t *testing.T, st *txState, call func() error) {
	t.Helper()
	if err := mustReject(t, st, call); err.Error() != disabledText {
		t.Errorf("lỗi = %q, cần đúng %q", err, disabledText)
	}
}

func putState(t *testing.T, st *txState, key string, v interface{}) {
	t.Helper()
	b, err := json.Marshal(v)
	must(t, err)
	st.state[key] = b
}

// legacyBatch ghi thẳng một lô đã đóng vào sổ cái, đúng như CommitBatch trước B03-FC đã ghi.
func legacyBatch(t *testing.T, st *txState, batchID, setID string, refs []string) BatchRecord {
	t.Helper()
	rec := BatchRecord{BatchID: batchID, SetID: setID, Count: len(refs), Recorder: mspCountingBoard, Status: "COMMITTED"}
	if len(refs) > 0 {
		root, err := merkle.Root(refs)
		must(t, err)
		rec.Root = root
	}
	putState(t, st, "batch:"+batchID, rec)
	putState(t, st, "batchofset:"+setID, batchID)
	return rec
}

func setStatus(t *testing.T, st *txState, setID string) string {
	t.Helper()
	var rec ExpectedSetRecord
	must(t, json.Unmarshal(st.state["expectedset:"+setID], &rec))
	return rec.Status
}

type identity struct{ msp, role, id string }

// everyIdentity: ba tổ chức nhân ba vai trò, và một counting officer thứ hai của Org2.
func everyIdentity() []identity {
	ids := []identity{{mspCountingBoard, roleCountingOfficer, "officer-a2"}}
	for _, msp := range []string{mspCommission, mspCountingBoard, mspSupervisor} {
		for _, role := range []string{"", roleCountingOfficer, roleSupervisor} {
			ids = append(ids, identity{msp, role, msp + "/" + role})
		}
	}
	return ids
}

func TestDCF01DCF02DCF03DCF15DisabledForEveryIdentity(t *testing.T) {
	st, c, officer := b01Ledger()
	setupLockedSet(t, st, c, "S", 2)
	putState(t, st, "expectedset:E", ExpectedSetRecord{SetID: "E", Status: setLocked, Attested: true})
	spare := baseBallot()
	must(t, spare.send(st, c, officer))
	for _, who := range everyIdentity() {
		ctx := ctxAsID(st, who.msp, who.role, who.id)
		for name, call := range map[string]func() error{
			"AttestEmptySet": func() error { return c.AttestEmptySet(ctx, "E-new") },
			"ProposeSupersedeExpectedSet": func() error {
				return c.ProposeSupersedeExpectedSet(ctx, "S", "S2", refsArg(spare.commitment()), "lý do")
			},
			"CommitBatch":          func() error { return c.CommitBatch(ctx, "b", "S") },
			"CommitBatch/tập rỗng": func() error { return c.CommitBatch(ctx, "b2", "E") },
		} {
			t.Run(who.id+"/"+name, func(t *testing.T) { mustBeDisabled(t, st, call) })
		}
	}
	for _, batchID := range []string{"b", "b2"} {
		if ok, err := c.VerifyBatch(officer, batchID); ok || err == nil || !strings.Contains(err.Error(), "không có lô") {
			t.Errorf("VerifyBatch(%s) = %v, %v", batchID, ok, err)
		}
	}
}

func TestDCF04DCF05DCF14DCF17LockIsOnlyForAnotherSupervisor(t *testing.T) {
	st, c, _ := b01Ledger()
	registrar := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "person-a")
	must(t, c.RegisterExpectedBallots(registrar, "S", refsArg(baseBallot().commitment())))
	lock := func(msp, role, id string) func() error {
		return func() error { return c.LockExpectedSet(ctxAsID(st, msp, role, id), "S") }
	}
	err := mustReject(t, st, lock(mspCountingBoard, roleCountingOfficer, "person-a"))
	if !strings.Contains(err.Error(), mspCountingBoard) {
		t.Errorf("người đăng ký phải bị chặn vì sai tổ chức: %v", err)
	}
	err = mustReject(t, st, lock(mspSupervisor, roleSupervisor, "person-a"))
	if !strings.Contains(err.Error(), "trùng người đăng ký") {
		t.Errorf("cùng định danh ở hai vai trò: %v", err)
	}
	for _, who := range everyIdentity() {
		if who.msp != mspSupervisor || who.role != roleSupervisor {
			t.Run(who.id, func(t *testing.T) { mustReject(t, st, lock(who.msp, who.role, who.id)) })
		}
	}
	if got := setStatus(t, st, "S"); got != setOpen {
		t.Fatalf("tập phải còn OPEN, là %s", got)
	}
	events := len(st.events)
	must(t, lock(mspSupervisor, roleSupervisor, "person-b")())
	var rec ExpectedSetRecord
	must(t, json.Unmarshal(st.state["expectedset:S"], &rec))
	if rec.Status != setLocked || rec.RecorderID != "person-a" || rec.LockedBy != "person-b" {
		t.Errorf("tập sau khi khóa: %+v", rec)
	}
	if len(st.events) != events+1 || st.events[events].Name != "ballot.audit.LockExpectedSet" {
		t.Errorf("phải có đúng một sự kiện khóa: %v", st.events[events:])
	}
	noBatchKey(t, st)
}

func noBatchKey(t *testing.T, st *txState) {
	t.Helper()
	for key := range st.state {
		if strings.HasPrefix(key, "batch:") || strings.HasPrefix(key, "batchofset:") {
			t.Errorf("không được tạo khóa %s", key)
		}
	}
}

// spyCtx ghi lại mọi lần hàm hỏi stub hoặc danh tính. Hàm bị tắt không được hỏi lần nào.
type spyCtx struct {
	*contractapi.TransactionContext
	calls []string
}

func (s *spyCtx) GetStub() shim.ChaincodeStubInterface {
	s.calls = append(s.calls, "GetStub")
	return s.TransactionContext.GetStub()
}
func (s *spyCtx) GetClientIdentity() cid.ClientIdentity {
	s.calls = append(s.calls, "GetClientIdentity")
	return s.TransactionContext.GetClientIdentity()
}

func TestDCF08DCF12GuardRunsBeforeAnyAccess(t *testing.T) {
	st, _, officer := b01Ledger()
	setupLockedSet(t, st, &testCC{}, "S", 1)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	cc := &BallotChaincode{}
	for name, tc := range map[string]struct {
		ctx  *contractapi.TransactionContext
		call func(ctx txCtx) error
	}{
		"AttestEmptySet": {supervisor, func(ctx txCtx) error { return cc.AttestEmptySet(ctx, "E") }},
		"CommitBatch":    {officer, func(ctx txCtx) error { return cc.CommitBatch(ctx, "b", "S") }},
		"ProposeSupersedeExpectedSet": {officer, func(ctx txCtx) error {
			return cc.ProposeSupersedeExpectedSet(ctx, "S", "S2", refsArg(baseBallot().commitment()), "lý do")
		}},
	} {
		t.Run(name, func(t *testing.T) {
			spy := &spyCtx{TransactionContext: tc.ctx}
			if err := tc.call(spy); err == nil || err.Error() != disabledText {
				t.Errorf("lỗi = %v", err)
			}
			if len(spy.calls) != 0 {
				t.Errorf("hàm bị tắt vẫn truy cập %v", spy.calls)
			}
		})
	}

	// Kiểm tĩnh: chốt chặn là câu lệnh đầu tiên và không phụ thuộc cờ, cấu hình hay biến môi trường.
	fset := token.NewFileSet()
	file, err := parser.ParseFile(fset, "main.go", nil, 0)
	must(t, err)
	for _, imp := range file.Imports {
		if imp.Path.Value == `"os"` || imp.Path.Value == `"flag"` {
			t.Errorf("main.go không được import %s", imp.Path.Value)
		}
	}
	first := map[string]string{}
	for _, decl := range file.Decls {
		if f, ok := decl.(*ast.FuncDecl); ok && len(f.Body.List) > 0 {
			var src strings.Builder
			must(t, printer.Fprint(&src, fset, f.Body.List[0]))
			first[f.Name.Name] = src.String()
			if f.Name.Name == "main" { // cả thân hàm: không gắn hook, không đổi hay thêm contract sau đó
				src.Reset()
				must(t, printer.Fprint(&src, fset, f.Body))
				first["main"] = src.String()
			}
		}
	}
	if got := first["disabledPendingB03"]; got != `return errors.New("`+disabledText+`")` {
		t.Errorf("disabledPendingB03 phải luôn trả lỗi: %q", got)
	}
	if got := first["main"]; got != `{
	cc, err := contractapi.NewChaincode(new(BallotChaincode))
	if err != nil {
		panic(err)
	}
	if err := cc.Start(); err != nil {
		panic(err)
	}
}` {
		t.Errorf("main() phải chỉ đăng ký BallotChaincode rồi chạy: %s", got)
	}
	for _, name := range []string{"AttestEmptySet", "CommitBatch", "ProposeSupersedeExpectedSet"} {
		if first[name] != "if err := disabledPendingB03(); err != nil {\n\treturn err\n}" {
			t.Errorf("%s: câu lệnh đầu tiên là %q", name, first[name])
		}
	}
}

func TestDCF08DCF16NoExportedFunctionClosesOrReplacesASet(t *testing.T) {
	st, c, officer := b01Ledger()
	refs := setupLockedSet(t, st, c, "S", 2)
	spare := baseBallot()
	must(t, c.RegisterExpectedBallots(officer, "S-open", refsArg(spare.commitment())))
	// Mọi hàm chaincode được phép công khai, với tham số hợp lệ. Thêm hàm mới thì phải thêm vào đây.
	args := map[string][]string{
		"AttestEmptySet":              {"E"},
		"CommitBatch":                 {"b", "S"},
		"GetBallotCommit":             {refs[0]},
		"LockExpectedSet":             {"S-open"},
		"ProposeSupersedeExpectedSet": {"S", "S2", refsArg(imageOf("thay thế")), "lý do"},
		"RecordBallot":                {spare.pseudoID, spare.commitment()},
		"RecordModelAnchor":           {testImageSHA, testImageSHA},
		"RegisterExpectedBallots":     {"S3", refsArg(imageOf("ref mới"))},
		"VerifyBallot":                {testPseudoID},
		"VerifyBatch":                 {"b"},
	}
	exported := exportedFunctions()
	for _, name := range exported {
		if args[name] == nil {
			t.Fatalf("hàm %s chưa được duyệt trong danh sách công khai", name)
		}
	}
	if len(exported) != len(args) {
		t.Errorf("danh sách hàm công khai khác bản đã duyệt: %v", exported)
	}
	// Hook của contractapi chạy quanh mọi giao dịch và cũng ghi được sổ cái, nên không được có hook nào.
	hooks := &BallotChaincode{}
	if hooks.GetBeforeTransaction() != nil || hooks.GetAfterTransaction() != nil || hooks.GetUnknownTransaction() != nil {
		t.Error("chaincode không được có transaction hook")
	}
	// Hai lượt trên cùng một sổ cái: lời gọi của danh tính này có thể mở đường cho danh tính khác.
	for round := 0; round < 2; round++ {
		for _, who := range everyIdentity() {
			for _, name := range exported {
				ctx := ctxAsID(st, who.msp, who.role, who.id)
				st.transient = map[string][]byte{"salt": []byte(spare.salt), "record": recordJSON(spare.pred, spare.conf, spare.image)}
				_, _ = invoke(ctx, name, args[name])
			}
		}
	}
	noBatchKey(t, st)
	for _, setID := range []string{"S", "S-open"} { // S-open được khóa hợp lệ ở lượt đầu
		if got := setStatus(t, st, setID); got != setLocked {
			t.Errorf("%s có trạng thái %s", setID, got)
		}
	}
	if st.state["ballotcommit:"+spare.commitment()] == nil || st.state["expectedset:S3"] == nil {
		t.Error("tham số của RecordBallot và RegisterExpectedBallots phải hợp lệ thì test này mới có nghĩa")
	}
}

// exportedFunctions: hàm công khai của chaincode, trừ các hàm có sẵn của contractapi.Contract.
func exportedFunctions() (names []string) {
	cc, base := reflect.TypeOf(&BallotChaincode{}), reflect.TypeOf(&contractapi.Contract{})
	for i := 0; i < cc.NumMethod(); i++ {
		if _, inherited := base.MethodByName(cc.Method(i).Name); !inherited {
			names = append(names, cc.Method(i).Name)
		}
	}
	return names
}

// invoke gọi một hàm chaincode theo tên trong một giao dịch, trả về mọi giá trị trừ lỗi, và lỗi.
func invoke(ctx *contractapi.TransactionContext, name string, args []string) (values []interface{}, err error) {
	in := []reflect.Value{reflect.ValueOf(ctx)}
	for _, a := range args {
		in = append(in, reflect.ValueOf(a))
	}
	err = runTx(ctx, func() error {
		out := reflect.ValueOf(&BallotChaincode{}).MethodByName(name).Call(in)
		for _, v := range out[:len(out)-1] {
			values = append(values, v.Interface())
		}
		e, _ := out[len(out)-1].Interface().(error)
		return e
	})
	return values, err
}

// ---- B04-FC: ghim bề mặt đọc và dữ liệu lộ ra khi chưa có nhật ký kiểm toán hạn chế (A-AC-24, T-ACF-*) ----
// Q-06 vẫn NOT_IMPLEMENTED. recorderId/lockedBy vẫn đọc được từ block và state bởi thành viên kênh (PD-31 = a).

// approvedFunctions: mười hàm được duyệt và kiểu trả về trong metadata của contract ("" = chỉ trả lỗi).
var approvedFunctions = map[string]string{
	"AttestEmptySet":              "",
	"CommitBatch":                 "",
	"GetBallotCommit":             `{"$ref":"#/components/schemas/BallotCommitRecord"}`,
	"LockExpectedSet":             "",
	"ProposeSupersedeExpectedSet": "",
	"RecordBallot":                "",
	"RecordModelAnchor":           "",
	"RegisterExpectedBallots":     "",
	"VerifyBallot":                `{"type":"boolean"}`,
	"VerifyBatch":                 `{"type":"boolean"}`,
}

// metadataStub gọi hàm hệ thống GetMetadata; chạm vào phần khác của stub sẽ panic.
type metadataStub struct{ shim.ChaincodeStubInterface }

func (metadataStub) GetFunctionAndParameters() (string, []string) {
	return "org.hyperledger.fabric:GetMetadata", nil
}
func (metadataStub) GetCreator() ([]byte, error) { return nil, nil }

func TestACF01ACF08OnlyApprovedFunctionsAndReturnTypes(t *testing.T) {
	cc, err := contractapi.NewChaincode(new(BallotChaincode)) // đúng như main(), xem T-DCF-12
	must(t, err)
	resp := cc.Invoke(metadataStub{})
	var md struct {
		Contracts map[string]struct {
			Transactions []struct {
				Name    string
				Returns json.RawMessage
			}
		}
		Components struct {
			Schemas map[string]struct{ Properties map[string]interface{} }
		}
	}
	if err := json.Unmarshal(resp.Payload, &md); err != nil {
		t.Fatalf("GetMetadata: %d %s %v", resp.Status, resp.Message, err)
	}
	got := map[string]map[string]string{}
	for contract, c := range md.Contracts {
		got[contract] = map[string]string{}
		for _, tx := range c.Transactions {
			got[contract][tx.Name] = string(tx.Returns)
		}
	}
	system := got["org.hyperledger.fabric"]
	if len(got) != 2 || len(system) != 1 || system["GetMetadata"] == "" {
		t.Errorf("chỉ được có BallotChaincode và GetMetadata (chỉ trả metadata): %v", got)
	}
	if !reflect.DeepEqual(got["BallotChaincode"], approvedFunctions) {
		t.Errorf("hàm hoặc kiểu trả về khác bản đã duyệt: %v", got["BallotChaincode"])
	}
	record := md.Components.Schemas["BallotCommitRecord"].Properties
	if len(md.Components.Schemas) != 1 || len(record) != 2 || record["commit"] == nil || record["recorder"] == nil {
		t.Errorf("trường trả về khác bản đã duyệt: %v", md.Components.Schemas)
	}
	reflected := exportedFunctions()
	for _, name := range reflected {
		if _, ok := approvedFunctions[name]; !ok {
			t.Errorf("hàm %s chưa được duyệt", name)
		}
	}
	if len(reflected) != len(approvedFunctions) {
		t.Errorf("reflection thấy %v", reflected)
	}
}

func TestACF02NoHistoryRangeOrRichQuery(t *testing.T) {
	forbidden := regexp.MustCompile(`Get\w*(HistoryForKey|ByRange|ByPartialCompositeKey|QueryResult)`)
	scanned := 0
	for _, pattern := range []string{"*.go", "merkle/*.go"} {
		files, err := filepath.Glob(pattern)
		must(t, err)
		for _, file := range files {
			if strings.HasSuffix(file, "_test.go") {
				continue
			}
			src, err := os.ReadFile(file)
			must(t, err)
			scanned++
			if found := forbidden.FindAllString(string(src), -1); found != nil {
				t.Errorf("%s dùng %v", file, found)
			}
		}
	}
	if scanned != 2 {
		t.Errorf("phải quét main.go và merkle/merkle.go, đã quét %d file", scanned)
	}
}

func TestACF03GetBallotCommitReturnsCommitAndMSPOnly(t *testing.T) {
	st, c, _ := b01Ledger()
	b := baseBallot()
	must(t, b.send(st, c, ctxAsID(st, mspCountingBoard, roleCountingOfficer, "x509::CN=officer")))
	for _, who := range everyIdentity() {
		values, err := invoke(ctxAsID(st, who.msp, who.role, who.id), "GetBallotCommit", []string{b.commitment()})
		must(t, err)
		raw, err := json.Marshal(values[0])
		must(t, err)
		var got map[string]interface{}
		must(t, json.Unmarshal(raw, &got))
		if want := map[string]interface{}{"commit": b.commitment(), "recorder": mspCountingBoard}; !reflect.DeepEqual(got, want) {
			t.Errorf("%s nhận %v", who.id, got)
		}
	}
}

func TestACF04ACF06VerifyBallotRoleMatrix(t *testing.T) {
	st, c, officer := b01Ledger()
	b := baseBallot()
	must(t, b.send(st, c, officer))
	denied := 0
	for _, who := range everyIdentity() {
		t.Run(who.id, func(t *testing.T) {
			ok, err := c.VerifyBallot(ctxAsID(st, who.msp, who.role, who.id), b.pseudoID)
			if (who.msp == mspCountingBoard && who.role == roleCountingOfficer) || (who.msp == mspSupervisor && who.role == roleSupervisor) {
				if err != nil || !ok {
					t.Errorf("danh tính được phép phải nhận true: %v, %v", ok, err)
				}
				return
			}
			denied++
			if err == nil || ok || !strings.Contains(err.Error(), "không được phép xác minh phiếu") {
				t.Fatalf("phải bị từ chối vì MSP/role: %v, %v", ok, err)
			}
			for _, secret := range []string{b.pred, b.conf, b.image, b.pseudoID, b.salt, hex.EncodeToString([]byte(b.salt))} {
				if strings.Contains(err.Error(), secret) {
					t.Errorf("lỗi chứa dữ liệu private: %v", err)
				}
			}
		})
	}
	if denied != 7 {
		t.Errorf("phải có đúng 7 danh tính bị từ chối, có %d", denied)
	}

	// Danh tính được phép, bản ghi private hỏng: trả false hoặc lỗi, không kèm nội dung bản ghi.
	key := "ballotpriv:" + b.pseudoID
	good := string(st.private[key])
	for name, record := range map[string]string{
		"không khớp cam kết": strings.Replace(good, `"conf":"0.9371"`, `"conf":"0.1234"`, 1),
		"JSON cụt":           good[:len(good)-1],
		"salt hỏng":          strings.Replace(good, `"commitSalt":"`, `"commitSalt":"zz`, 1),
	} {
		st.private[key] = []byte(record)
		ok, err := c.VerifyBallot(officer, b.pseudoID)
		if record == good || ok || (err == nil) != (name == "không khớp cam kết") {
			t.Errorf("%s: %v, %v", name, ok, err)
		}
		if err != nil {
			for _, secret := range []string{b.pred, b.conf, b.image, b.salt, hex.EncodeToString([]byte(b.salt))} {
				if strings.Contains(err.Error(), secret) {
					t.Errorf("%s: lỗi chứa dữ liệu private: %v", name, err)
				}
			}
		}
	}
}

func TestACF05EventPayloadFields(t *testing.T) {
	st, c, _ := b01Ledger()
	officer := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "x509::CN=officer")
	supervisor := ctxAsID(st, mspSupervisor, roleSupervisor, "x509::CN=supervisor")
	must(t, c.RecordModelAnchor(ctxAsID(st, mspCommission, "", "x509::CN=commission"), testImageSHA, testImageSHA))
	b := baseBallot()
	must(t, b.send(st, c, officer))
	more := imageOf("ref thứ hai")
	must(t, c.RegisterExpectedBallots(officer, "S", refsArg(b.commitment())))
	must(t, c.RegisterExpectedBallots(officer, "S", refsArg(more)))
	must(t, c.LockExpectedSet(supervisor, "S"))
	var names []string
	for _, ev := range st.events {
		names = append(names, strings.TrimPrefix(ev.Name, "ballot.audit."))
		var payload map[string]string // mọi giá trị là chuỗi: không có danh sách hay object lồng nhau
		must(t, json.Unmarshal(ev.Payload, &payload))
		var keys []string
		for k := range payload {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		if want := []string{"action", "actorMsp", "actorRole", "object", "reason", "ts", "txId"}; !reflect.DeepEqual(keys, want) {
			t.Errorf("%s có trường %v", ev.Name, keys)
		}
		if strings.Contains(string(ev.Payload), "x509") {
			t.Errorf("%s chứa định danh chứng thư: %s", ev.Name, ev.Payload)
		}
		if strings.Contains(ev.Name, "Expected") && (strings.Contains(string(ev.Payload), b.commitment()) || strings.Contains(string(ev.Payload), more)) {
			t.Errorf("%s chứa refs của tập: %s", ev.Name, ev.Payload)
		}
	}
	want := []string{"RecordModelAnchor", "RecordBallot", "RegisterExpectedBallots", "RegisterExpectedBallots", "LockExpectedSet"}
	if !reflect.DeepEqual(names, want) {
		t.Errorf("sự kiện: %v", names)
	}
}

func TestACF09NoClientIDInErrorsResultsOrEvents(t *testing.T) {
	st, c, _ := b01Ledger()
	registrar := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "x509::CN=registrar")
	b, spare := baseBallot(), baseBallot()
	b.pseudoID, b.image = strings.Repeat("cd", pseudoIDSize), imageOf("phiếu đã ghi")
	must(t, b.send(st, c, registrar))
	must(t, c.RegisterExpectedBallots(registrar, "S", refsArg(b.commitment())))
	must(t, c.LockExpectedSet(ctxAsID(st, mspSupervisor, roleSupervisor, "x509::CN=locker"), "S"))
	must(t, c.RegisterExpectedBallots(registrar, "S-open", refsArg(spare.commitment())))
	putState(t, st, "expectedset:S-empty", ExpectedSetRecord{SetID: "S-empty", Status: setOpen, RecorderID: "x509::CN=registrar"})
	legacyBatch(t, st, "L", "S-gone", nil)

	// Mỗi phiếu dưới đây sai ở đúng một chỗ và mang transient của chính nó.
	bad := func(edit func(*ballot)) ballot {
		x := baseBallot()
		x.pseudoID, x.image = strings.Repeat("ef", pseudoIDSize), imageOf("phiếu khác")
		edit(&x)
		return x
	}
	onlyCommitExists := bad(func(x *ballot) { x.conf = "0.1000" })
	putState(t, st, "ballotcommit:"+onlyCommitExists.commitment(), BallotCommitRecord{onlyCommitExists.commitment(), mspCountingBoard})
	ballots := []ballot{
		spare, onlyCommitExists,
		bad(func(x *ballot) { x.pseudoID = b.pseudoID }),
		bad(func(x *ballot) { x.image = b.image }),
		bad(func(x *ballot) { x.commit = b.commitment() }),
		bad(func(x *ballot) { x.commit = "x" }),
		bad(func(x *ballot) { x.pseudoID = "x" }),
		bad(func(x *ballot) { x.salt = "ngắn" }),
		bad(func(x *ballot) { x.pred = "zz" }),
		bad(func(x *ballot) { x.conf = "9" }),
		bad(func(x *ballot) { x.image = "x" }),
	}
	// Các hàm còn lại: tham số hợp lệ, trùng với dữ liệu đã có, và sai định dạng.
	calls := map[string][][]string{
		"AttestEmptySet":              {{"E"}, {"S"}, {""}},
		"CommitBatch":                 {{"b", "S"}, {"L", "S"}, {"", ""}},
		"GetBallotCommit":             {{b.commitment()}, {"x"}},
		"LockExpectedSet":             {{"S-open"}, {"S"}, {"S-empty"}, {"không có"}},
		"ProposeSupersedeExpectedSet": {{"S", "S2", refsArg(imageOf("mới")), "lý do"}, {"S", "S-open", "[]", ""}},
		"RecordBallot":                {{spare.pseudoID, spare.commitment()}},
		"RecordModelAnchor":           {{testImageSHA, testImageSHA}, {"x", "x"}},
		"RegisterExpectedBallots":     {{"S3", refsArg(imageOf("mới"))}, {"S", refsArg(imageOf("khác"))}, {"S4", refsArg(b.commitment())}, {"S5", "[]"}, {"S6", refsArg(testImageSHA, testImageSHA)}, {"S7", refsArg("x")}, {"", "x"}},
		"VerifyBallot":                {{b.pseudoID}, {"x"}},
		"VerifyBatch":                 {{"b"}, {"L"}},
	}
	ids := everyIdentity()
	for i := range ids {
		ids[i].id = "x509::CN=caller-" + strconv.Itoa(i)
	}
	// Người đăng ký dùng cùng định danh ở vai trò giám sát (T-DCF-05) phải đi trước giám sát hợp lệ.
	ids = append([]identity{{mspSupervisor, roleSupervisor, "x509::CN=registrar"}}, ids...)
	var texts []string
	rejected := map[string]int{}
	call := func(who identity, name string, args []string, transient map[string][]byte) {
		st.transient = transient
		values, err := invoke(ctxAsID(st, who.msp, who.role, who.id), name, args)
		raw, jsonErr := json.Marshal(values)
		must(t, jsonErr)
		texts = append(texts, string(raw))
		if err != nil {
			rejected[name]++
			texts = append(texts, err.Error())
		}
	}
	for _, who := range ids {
		for _, x := range ballots {
			call(who, "RecordBallot", []string{x.pseudoID, x.commitment()},
				map[string][]byte{"salt": []byte(x.salt), "record": recordJSON(x.pred, x.conf, x.image)})
		}
		for _, name := range exportedFunctions() {
			if len(calls[name]) == 0 {
				t.Errorf("hàm %s chưa có ca kiểm", name)
			}
			for _, args := range calls[name] {
				call(who, name, args, map[string][]byte{"salt": []byte(spare.salt)})
				call(who, name, args, map[string][]byte{"salt": []byte(spare.salt), "record": []byte("{")})
			}
		}
	}
	for _, ev := range st.events {
		texts = append(texts, ev.Name+string(ev.Payload))
	}
	for _, text := range texts {
		if strings.Contains(text, "x509") || strings.Contains(text, "CN=") {
			t.Errorf("lộ định danh người gọi: %s", text)
		}
	}
	if len(rejected) != len(approvedFunctions) {
		t.Errorf("mọi hàm phải có ít nhất một ca bị từ chối: %v", rejected)
	}
	// Mọi nhánh từ chối còn chạy được trong main.go phải thật sự được đi qua.
	for _, reason := range []string{
		"MSP Org1MSP không được phép", "role \"\" không được phép", "không được phép xác minh phiếu", disabledText,
		"pseudoID phải là hex", "commit phải là hex", "imageSha256 phải là hex", "ref phải là hex", "đã tồn tại, không ghi đè",
		"transient 'salt' phải dài", "thiếu transient 'record'", "'record' không đúng định dạng", "nhãn không thuộc",
		"conf phải là số", "commit không khớp", "pseudoID đã được dùng", "ảnh khai báo đã được ghi",
		"không có commit", "không đọc được private data", "setID rỗng", "refs rỗng", "không ở trạng thái OPEN",
		"trùng lặp trong tập", "đã thuộc một tập khác", "không có tập", "tập rỗng", "không được trùng người đăng ký", "không có lô",
	} {
		if !strings.Contains(strings.Join(texts, "\n"), reason) {
			t.Errorf("chưa đi qua nhánh lỗi %q", reason)
		}
	}
	if st.state["ballotcommit:"+spare.commitment()] == nil {
		t.Error("RecordBallot hợp lệ phải thành công một lần")
	}
	if !strings.Contains(string(st.state["expectedset:S"]), "x509::CN=locker") {
		t.Error("sổ cái phải đang giữ định danh thô thì test này mới có nghĩa (PD-31)")
	}
}
