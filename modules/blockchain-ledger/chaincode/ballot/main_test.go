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

// txBuffer: lời ghi của một giao dịch. puts/dels/privPuts/setEvents đếm mọi lần GỌI ghi, kể cả khi giao dịch
// bị từ chối: chỉ nhìn state sau cùng thì không thấy được, vì lời ghi của giao dịch lỗi luôn bị bỏ.
// state[k] == nil là lệnh xóa. reads/privGets ghi lại các lần đọc (T-B02-12, T-B02-17).
type txBuffer struct {
	state, private            map[string][]byte
	event                     *fakeEvent
	puts, privPuts, setEvents int
	dels, privGets            int
	reads                     []string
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
		if v == nil {
			delete(st.state, k)
		} else {
			st.state[k] = v
		}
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
func (c *testCC) LockExpectedSet(ctx txCtx, setID string, count int, root string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.LockExpectedSet(ctx, setID, count, root) })
}
func (c *testCC) AttestEmptySet(ctx txCtx, setID string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.AttestEmptySet(ctx, setID) })
}
func (c *testCC) CommitBatch(ctx txCtx, batchID, setID, refsJSON string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.CommitBatch(ctx, batchID, setID, refsJSON) })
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

func (s fakeStub) GetState(k string) ([]byte, error) {
	s.st.tx.reads = append(s.st.tx.reads, k)
	return s.st.state[k], nil
}
func (s fakeStub) DelState(k string) error {
	s.st.tx.dels++
	s.st.tx.state[k] = nil
	return nil
}
func (s fakeStub) GetPrivateData(coll, k string) ([]byte, error) {
	if coll != "BallotPrivate" {
		return nil, errors.New("collection không tồn tại: " + coll)
	}
	s.st.tx.privGets++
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
	st.state["old"] = []byte("v")
	write := func(result error) error {
		return runTx(ctx, func() error {
			_ = stub.PutState("k", []byte("v"))
			_ = stub.DelState("old")
			_ = stub.PutPrivateData(privateColl, "p", []byte("v"))
			_ = stub.SetEvent("first", nil)
			_ = stub.SetEvent("last", nil)
			if v, _ := stub.GetState("k"); v != nil {
				t.Fatal("GetState không được trả về lời ghi chưa commit")
			}
			if v, _ := stub.GetState("old"); v == nil {
				t.Fatal("GetState không được thấy lệnh xóa chưa commit")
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
	if len(st.state) != 1 || st.state["old"] == nil || len(st.private)+len(st.events) != 0 {
		t.Fatal("lời ghi của giao dịch lỗi phải bị bỏ")
	}
	if st.tx.puts != 1 || st.tx.dels != 1 || st.tx.privPuts != 1 || st.tx.setEvents != 2 {
		t.Fatalf("phải đếm cả lời ghi của giao dịch lỗi: %+v", st.tx)
	}
	if err := write(nil); err != nil {
		t.Fatal(err)
	}
	if _, kept := st.state["old"]; kept {
		t.Fatal("lệnh xóa của giao dịch thành công phải được áp dụng")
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
	refs := setupLockedSet(t, st, c, sid("locked"), 1)
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	more, _ := json.Marshal(refs)
	if err := c.RegisterExpectedBallots(officer, sid("locked"), string(more)); err == nil {
		t.Fatal("đăng ký thêm vào tập đã khóa phải bị từ chối")
	}
}

func TestRegisterExpectedBallotsRejectsWrongRole(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit})
	if err := c.RegisterExpectedBallots(supervisor, sid("y"), string(refsJSON)); err == nil {
		t.Fatal("supervisor không được tự đăng ký expected set")
	}
}

func TestCommitBatchSingleBallot(t *testing.T) {
	st, c, officer := b01Ledger()
	refs := setupLockedSet(t, st, c, sid("single"), 1)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("single"), sid("single"), refsArg(refs...)) })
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

// recordBallots ghi n phiếu giả lập và trả về commitment theo thứ tự tăng dần.
func recordBallots(t *testing.T, st *txState, c *testCC, tag string, n int) []string {
	t.Helper()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	var refs []string
	for i := 0; i < n; i++ {
		b := taggedBallot(tag + "-" + strconv.Itoa(i))
		must(t, b.send(st, c, officer))
		refs = append(refs, b.commitment())
	}
	sort.Strings(refs)
	return refs
}

func setupLockedSet(t *testing.T, st *txState, c *testCC, setID string, n int) []string {
	t.Helper()
	refs := recordBallots(t, st, c, setID, n)
	must(t, c.RegisterExpectedBallots(ctxAs(st, mspCountingBoard, roleCountingOfficer), setID, refsArg(refs...)))
	must(t, c.lockStored(ctxAs(st, mspSupervisor, roleSupervisor), setID))
	return refs
}

func TestCommitBatchHappyPath(t *testing.T) {
	st, c, officer := b01Ledger()
	refs := setupLockedSet(t, st, c, sid("1"), 3)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("1"), sid("1"), refsArg(refs...)) })
	if ok, err := c.VerifyBatch(officer, bid("1")); ok || err == nil || !strings.Contains(err.Error(), "không có lô") {
		t.Fatalf("VerifyBatch phải báo không có lô: %v, %v", ok, err)
	}
}

func TestCommitBatchIdempotentRetry(t *testing.T) {
	st, c, officer := b01Ledger()
	refs := setupLockedSet(t, st, c, sid("1"), 2)
	legacyBatch(t, st, bid("1"), sid("1"), refs)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("1"), sid("1"), refsArg(refs...)) })
}

func TestCommitBatchConflictingBatchIDRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	legacyBatch(t, st, bid("1"), sid("1"), setupLockedSet(t, st, c, sid("1"), 1))
	refs := setupLockedSet(t, st, c, sid("2"), 1)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("1"), sid("2"), refsArg(refs...)) })
}

// Từ B02 việc khóa đã bị từ chối khi một ref chưa có ballotcommit.
func TestCommitBatchRejectsMissingLedgerRecord(t *testing.T) {
	st, c, officer := b01Ledger()
	ghost := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, sid("ghost"), refsArg(ghost)))
	mustReject(t, st, func() error { return c.lockStored(ctxAs(st, mspSupervisor, roleSupervisor), sid("ghost")) })
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("ghost"), sid("ghost"), refsArg(ghost)) })
}

func TestRegisterExpectedBallotsRejectsDuplicateRef(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit, commit})
	if err := c.RegisterExpectedBallots(officer, sid("dup"), string(refsJSON)); err == nil {
		t.Fatal("ref trùng trong cùng lần đăng ký phải bị từ chối")
	}
}

func TestLockExpectedSetRejectsWrongRole(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit})
	if err := c.RegisterExpectedBallots(officer, sid("x"), string(refsJSON)); err != nil {
		t.Fatal(err)
	}
	if err := c.lockStored(officer, sid("x")); err == nil {
		t.Fatal("counting officer không được khóa tập (chỉ supervisor)")
	}
}

func TestAttestEmptySetAndCommit(t *testing.T) {
	st, c, officer := b01Ledger()
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	mustBeDisabled(t, st, func() error { return c.AttestEmptySet(supervisor, sid("empty")) })
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("empty"), sid("empty"), "[]") })
}

func TestCommitBatchRejectsUnattestedEmptySet(t *testing.T) {
	// Không hàm nào tạo được set LOCKED rỗng, nên build trực tiếp state giả lập.
	st, c, officer := b01Ledger()
	putState(t, st, "expectedset:"+sid("bad"), ExpectedSetRecord{SetID: sid("bad"), Refs: []string{}, Status: setLocked})
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("bad"), sid("bad"), "[]") })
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
			refs := setupLockedSet(t, st, c, sid("size"), n)
			mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("size"), sid("size"), refsArg(refs...)) })
		})
	}
}

// TestVerifyBatchUnchanged: CommitBatch đang tắt nên lô được ghi thẳng vào sổ cái, để VerifyBatch vẫn được kiểm.
func TestVerifyBatchUnchanged(t *testing.T) {
	for _, n := range []int{1, 2, 3, 6} {
		t.Run(strconv.Itoa(n), func(t *testing.T) {
			st, c, officer := b01Ledger()
			refs := setupLockedSet(t, st, c, sid("S"), n)
			good := legacyBatch(t, st, bid("L"), sid("S"), refs)
			verify := func(want bool, why string) {
				t.Helper()
				if ok, err := c.VerifyBatch(officer, bid("L")); err != nil || ok != want {
					t.Errorf("%s: verify = %v, %v", why, ok, err)
				}
			}
			verify(true, "lô đúng")
			bad := good
			bad.Root = imageOf("root sai")
			putState(t, st, "batch:"+bid("L"), bad)
			verify(false, "root sai")
			bad = good
			bad.Count++
			putState(t, st, "batch:"+bid("L"), bad)
			verify(false, "count sai")
			putState(t, st, "batch:"+bid("L"), good)
			delete(st.state, "ballotcommit:"+refs[n-1])
			verify(false, "thiếu một phiếu")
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
	refs := recordBallots(t, st, c, "same-id", 1)
	must(t, c.RegisterExpectedBallots(registrar, sid("same-id"), refsArg(refs...)))
	err := mustReject(t, st, func() error { return c.lockStored(locker, sid("same-id")) })
	if !strings.Contains(err.Error(), "trùng người đăng ký") {
		t.Fatalf("người khóa trùng định danh người đăng ký phải bị từ chối: %v", err)
	}
}

func TestAuditEventsEmittedForStateChanges(t *testing.T) {
	st := newLedger()
	c := &testCC{}
	refs := setupLockedSet(t, st, c, sid("audit"), 1) // RecordBallot + RegisterExpectedBallots + LockExpectedSet
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	mustBeDisabled(t, st, func() error { return c.CommitBatch(officer, bid("audit"), sid("audit"), refsArg(refs...)) })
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
	setupLockedSet(t, st, c, sid("old"), 1)
	corrected := baseBallot()
	must(t, corrected.send(st, c, officer))
	mustBeDisabled(t, st, func() error {
		return c.ProposeSupersedeExpectedSet(officer, sid("old"), sid("new"), refsArg(corrected.commitment()), "sửa sai: nhầm lô")
	})
}

func TestProposeSupersedeExpectedSetRejectsAfterCommit(t *testing.T) {
	st, c, officer := b01Ledger()
	legacyBatch(t, st, bid("committed"), sid("committed"), setupLockedSet(t, st, c, sid("committed"), 1))
	mustBeDisabled(t, st, func() error {
		return c.ProposeSupersedeExpectedSet(officer, sid("committed"), sid("committed-v2"), refsArg(baseBallot().commitment()), "lý do")
	})
}

func TestProposeSupersedeExpectedSetRejectsEmptyReason(t *testing.T) {
	st, c, officer := b01Ledger()
	setupLockedSet(t, st, c, sid("noreason"), 1)
	mustBeDisabled(t, st, func() error {
		return c.ProposeSupersedeExpectedSet(officer, sid("noreason"), sid("noreason-v2"), refsArg(baseBallot().commitment()), "")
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

var longHex = regexp.MustCompile(`(?i)[0-9a-f]{64}`)

// mustReject: lời gọi phải bị từ chối, không thử ghi lần nào và không đổi sổ cái (DN-AC-2). Lỗi không chứa
// ref, root hay mã băm định danh; ngoại lệ duy nhất là hai thông báo có từ trước của putNew.
func mustReject(t *testing.T, st *txState, call func() error) error {
	t.Helper()
	before := ledgerCopy(st)
	err := call()
	if err == nil {
		t.Fatal("phải bị từ chối")
	}
	if msg := err.Error(); longHex.MatchString(msg) && !strings.HasPrefix(msg, "khóa ballotcommit:") && !strings.HasPrefix(msg, "khóa model:") {
		t.Errorf("lỗi chứa ref, root hoặc mã băm định danh: %v", err)
	}
	if n := st.tx.puts + st.tx.dels + st.tx.privPuts + st.tx.setEvents; n != 0 {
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
	must(t, baseBallot().send(st, c, officer))
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(ref)))
	must(t, c.lockStored(ctxAs(st, mspSupervisor, roleSupervisor), sid("a")))
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("b"), refsArg(ref)) })
	if string(st.state["refowner:"+ref]) != `"`+sid("a")+`"` || st.state["expectedset:"+sid("b")] != nil {
		t.Fatal("refowner phải vẫn là set-a và set-b không được tạo")
	}
	must(t, c.RegisterExpectedBallots(officer, sid("b"), refsArg(imageOf("ref khác"))))
}

func TestDUP05aDUP13OtherCaseIsAFormatError(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(ref)))
	for _, v := range []string{strings.ToUpper(ref), mixedCase(ref)} {
		err := mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("b"), refsArg(v)) })
		if !strings.Contains(err.Error(), "ref phải là hex") {
			t.Errorf("phải là lỗi định dạng: %v", err)
		}
		if st.state["refowner:"+v] != nil {
			t.Error("không được có khóa cho cách viết khác")
		}
	}
	if string(st.state["refowner:"+ref]) != `"`+sid("a")+`"` {
		t.Error("refowner phải vẫn là set-a")
	}
}

func TestDUP11RefOwnedByOpenSetRejected(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(ref)))
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("b"), refsArg(ref)) })
}

func TestDUP12SameRefTwiceInOneRequest(t *testing.T) {
	st, c, officer := b01Ledger()
	ref := baseBallot().commitment()
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("b"), refsArg(ref, ref)) })
	if len(st.state) != 0 {
		t.Fatal("không khóa nào được ghi")
	}
}

func TestIMG01ImageHashNeverPublic(t *testing.T) {
	st, c, officer := b01Ledger()
	b := baseBallot()
	must(t, b.send(st, c, officer))
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(b.commitment())))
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
			"ref":         func() error { return c.RegisterExpectedBallots(officer, sid("a"), refsArg(spell(sha))) },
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
	// fresh < own < foreign: ref của tập khác đứng CUỐI, để ca "ref cuối" đúng như tên sau khi sắp.
	ordered := sorted(imageOf("ref own"), imageOf("ref foreign"), imageOf("ref fresh"))
	fresh, own, foreign := ordered[0], ordered[1], ordered[2]
	locked := recordBallots(t, st, c, "locked", 1)
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(own)))
	must(t, c.RegisterExpectedBallots(officer, sid("b"), refsArg(foreign)))
	must(t, c.RegisterExpectedBallots(officer, sid("locked"), refsArg(locked...)))
	must(t, c.lockStored(supervisor, sid("locked")))
	must(t, c.RecordModelAnchor(commission, own, own))

	register := func(ctx txCtx, set string, refs ...string) func() error {
		sort.Strings(refs) // để ca bị từ chối đúng vì lý do đã nêu, không phải vì thứ tự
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
		{"register/sai role", register(supervisor, sid("new"), fresh)},
		{"register/danh sách rỗng", register(officer, sid("new"))},
		{"register/ref chữ hoa", register(officer, sid("new"), strings.ToUpper(fresh))},
		{"register/ref lặp trong yêu cầu", register(officer, sid("new"), fresh, fresh)},
		{"register/ref đã có trong tập", register(officer, sid("a"), own)},
		{"register/ref của tập khác", register(officer, sid("new"), foreign)},
		{"register/ref cuối của tập khác", register(officer, sid("new"), fresh, foreign)},
		{"register/ref cuối đã có trong tập", register(officer, sid("a"), fresh, own)},
		{"register/tập mới, ref cuối của tập khác", register(officer, sid("new2"), fresh, own)},
		{"register/tập đã khóa", register(officer, sid("locked"), fresh)},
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
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(good.commitment())))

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
	must(t, c.RegisterExpectedBallots(officer, sid("a"), refsArg(ref)))
	message := func(set string) string {
		err := mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, set, refsArg(ref)) })
		return strings.ReplaceAll(strings.ReplaceAll(err.Error(), sid("a"), ""), sid("b"), "")
	}
	same, other := message(sid("a")), message(sid("b"))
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
	rec := BatchRecord{BatchID: batchID, SetID: setID, Refs: refs, Count: len(refs), RecorderHash: hashOf(mspCountingBoard)}
	if len(refs) > 0 {
		root, err := merkle.Root(refs)
		must(t, err)
		rec.Root = root
	}
	putState(t, st, "batch:"+batchID, rec)
	for _, ref := range refs {
		putState(t, st, "refbatch:"+ref, batchID)
	}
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
	refs := setupLockedSet(t, st, c, sid("S"), 2)
	putState(t, st, "expectedset:"+sid("E"), ExpectedSetRecord{SetID: sid("E"), Refs: []string{}, Status: setLocked})
	spare := baseBallot()
	must(t, spare.send(st, c, officer))
	for _, who := range everyIdentity() {
		ctx := ctxAsID(st, who.msp, who.role, who.id)
		for name, call := range map[string]func() error{
			"AttestEmptySet": func() error { return c.AttestEmptySet(ctx, sid("E-new")) },
			"ProposeSupersedeExpectedSet": func() error {
				return c.ProposeSupersedeExpectedSet(ctx, sid("S"), sid("S2"), refsArg(spare.commitment()), "lý do")
			},
			"CommitBatch":          func() error { return c.CommitBatch(ctx, bid("b"), sid("S"), refsArg(refs...)) },
			"CommitBatch/tập rỗng": func() error { return c.CommitBatch(ctx, bid("b2"), sid("E"), "[]") },
		} {
			t.Run(who.id+"/"+name, func(t *testing.T) { mustBeDisabled(t, st, call) })
		}
	}
	for _, batchID := range []string{bid("b"), bid("b2")} {
		if ok, err := c.VerifyBatch(officer, batchID); ok || err == nil || !strings.Contains(err.Error(), "không có lô") {
			t.Errorf("VerifyBatch(%s) = %v, %v", batchID, ok, err)
		}
	}
	noBatchKey(t, st)
}

func TestDCF04DCF05DCF14DCF17LockIsOnlyForAnotherSupervisor(t *testing.T) {
	st, c, _ := b01Ledger()
	registrar := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "person-a")
	refs := recordBallots(t, st, c, "lock", 1)
	must(t, c.RegisterExpectedBallots(registrar, sid("S"), refsArg(refs...)))
	lock := func(msp, role, id string) func() error {
		return func() error { return c.lockStored(ctxAsID(st, msp, role, id), sid("S")) }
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
	if got := setStatus(t, st, sid("S")); got != setProposed {
		t.Fatalf("tập phải còn PROPOSED, là %s", got)
	}
	events := len(st.events)
	must(t, lock(mspSupervisor, roleSupervisor, "person-b")())
	rec := storedSet(st, sid("S"))
	if rec.Status != setLocked || rec.RecorderHash != hashOf("person-a") || rec.ApproverHash != hashOf("person-b") {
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
		if strings.HasPrefix(key, "batch:") || strings.HasPrefix(key, "batchofset:") || strings.HasPrefix(key, "refbatch:") {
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
	refs := setupLockedSet(t, st, &testCC{}, sid("S"), 1)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	cc := &BallotChaincode{}
	for name, tc := range map[string]struct {
		ctx  *contractapi.TransactionContext
		call func(ctx txCtx) error
	}{
		"AttestEmptySet": {supervisor, func(ctx txCtx) error { return cc.AttestEmptySet(ctx, sid("E")) }},
		"CommitBatch":    {officer, func(ctx txCtx) error { return cc.CommitBatch(ctx, bid("b"), sid("S"), refsArg(refs...)) }},
		"ProposeSupersedeExpectedSet": {officer, func(ctx txCtx) error {
			return cc.ProposeSupersedeExpectedSet(ctx, sid("S"), sid("S2"), refsArg(baseBallot().commitment()), "lý do")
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
	// B02: sau chốt chặn chỉ còn đúng một lệnh trả lỗi, và không hàm nào trong main.go gọi commitBatch trước B03.
	for _, decl := range file.Decls {
		f, ok := decl.(*ast.FuncDecl)
		if !ok {
			continue
		}
		switch f.Name.Name {
		case "AttestEmptySet", "CommitBatch", "ProposeSupersedeExpectedSet":
			var src strings.Builder
			must(t, printer.Fprint(&src, fset, f.Body.List[len(f.Body.List)-1]))
			if len(f.Body.List) != 2 || src.String() != "return disabledPendingB03()" {
				t.Errorf("%s: thân hàm phải chỉ là chốt chặn", f.Name.Name)
			}
		}
	}
	ast.Inspect(file, func(n ast.Node) bool {
		if sel, ok := n.(*ast.SelectorExpr); ok && sel.Sel.Name == "commitBatch" {
			t.Errorf("main.go gọi commitBatch tại %s", fset.Position(sel.Pos()))
		}
		if call, ok := n.(*ast.CallExpr); ok {
			if id, ok := call.Fun.(*ast.Ident); ok && id.Name == "commitBatch" {
				t.Errorf("main.go gọi commitBatch tại %s", fset.Position(call.Pos()))
			}
		}
		return true
	})
}

func TestDCF08DCF16NoExportedFunctionClosesOrReplacesASet(t *testing.T) {
	st, c, officer := b01Ledger()
	refs := setupLockedSet(t, st, c, sid("S"), 2)
	spare := baseBallot()
	open := recordBallots(t, st, c, "open", 1)
	must(t, c.RegisterExpectedBallots(officer, sid("S-open"), refsArg(open...)))
	openRec := storedSet(st, sid("S-open"))
	// Mọi hàm chaincode được phép công khai, với tham số hợp lệ. Thêm hàm mới thì phải thêm vào đây.
	args := map[string][]string{
		"AttestEmptySet":              {sid("E")},
		"CommitBatch":                 {bid("b"), sid("S"), refsArg(refs...)},
		"GetBallotCommit":             {refs[0]},
		"ListUnbatchedRefs":           {sid("S")},
		"LockExpectedSet":             {sid("S-open"), strconv.Itoa(openRec.Count), openRec.Root},
		"ProposeSupersedeExpectedSet": {sid("S"), sid("S2"), refsArg(imageOf("thay thế")), "lý do"},
		"RecordBallot":                {spare.pseudoID, spare.commitment()},
		"RecordModelAnchor":           {testImageSHA, testImageSHA},
		"RegisterExpectedBallots":     {sid("S3"), refsArg(imageOf("ref mới"))},
		"RejectExpectedSet":           {sid("S-open")},
		"VerifyBallot":                {testPseudoID},
		"VerifyBatch":                 {bid("b")},
		"VerifySet":                   {sid("S")},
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
	for _, setID := range []string{sid("S"), sid("S-open")} { // S-open được khóa hợp lệ ở lượt đầu
		if got := setStatus(t, st, setID); got != setLocked {
			t.Errorf("%s có trạng thái %s", setID, got)
		}
	}
	if st.state["ballotcommit:"+spare.commitment()] == nil || st.state["expectedset:"+sid("S3")] == nil {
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
	method := reflect.ValueOf(&BallotChaincode{}).MethodByName(name)
	for i, a := range args {
		if method.Type().In(i+1).Kind() == reflect.Int {
			n, err := strconv.Atoi(a)
			if err != nil {
				return nil, err
			}
			in = append(in, reflect.ValueOf(n))
		} else {
			in = append(in, reflect.ValueOf(a))
		}
	}
	err = runTx(ctx, func() error {
		out := method.Call(in)
		for _, v := range out[:len(out)-1] {
			values = append(values, v.Interface())
		}
		e, _ := out[len(out)-1].Interface().(error)
		return e
	})
	return values, err
}

// ---- B04-FC: ghim bề mặt đọc và dữ liệu lộ ra khi chưa có nhật ký kiểm toán hạn chế (A-AC-24, T-ACF-*) ----
// Q-06 vẫn NOT_IMPLEMENTED. Từ B02 state giữ mã băm định danh; chứng thư vẫn đọc được từ block bởi thành viên kênh (PD-31 = a).

// approvedFunctions: mười ba hàm được duyệt và kiểu trả về trong metadata của contract ("" = chỉ trả lỗi).
var approvedFunctions = map[string]string{
	"AttestEmptySet":              "",
	"CommitBatch":                 "",
	"GetBallotCommit":             `{"$ref":"#/components/schemas/BallotCommitRecord"}`,
	"ListUnbatchedRefs":           `{"type":"array","items":{"type":"string"}}`,
	"LockExpectedSet":             "",
	"ProposeSupersedeExpectedSet": "",
	"RecordBallot":                "",
	"RecordModelAnchor":           "",
	"RegisterExpectedBallots":     "",
	"RejectExpectedSet":           "",
	"VerifyBallot":                `{"type":"boolean"}`,
	"VerifyBatch":                 `{"type":"boolean"}`,
	"VerifySet":                   `{"$ref":"#/components/schemas/SetVerification"}`,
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
	verification := md.Components.Schemas["SetVerification"].Properties
	if len(md.Components.Schemas) != 2 || len(record) != 2 || record["commit"] == nil || record["recorder"] == nil ||
		len(verification) != 2 || verification["status"] == nil || verification["verified"] == nil {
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
	must(t, c.RegisterExpectedBallots(officer, sid("S"), refsArg(b.commitment())))
	must(t, c.RegisterExpectedBallots(officer, sid("S2"), refsArg(more)))
	must(t, c.lockStored(supervisor, sid("S")))
	must(t, c.reject(supervisor, sid("S2")))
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
	want := []string{"RecordModelAnchor", "RecordBallot", "RegisterExpectedBallots", "RegisterExpectedBallots", "LockExpectedSet", "RejectExpectedSet"}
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
	must(t, c.RegisterExpectedBallots(registrar, sid("S"), refsArg(b.commitment())))
	must(t, c.lockStored(ctxAsID(st, mspSupervisor, roleSupervisor, "x509::CN=locker"), sid("S")))
	open := recordBallots(t, st, c, "open", 1)
	must(t, c.RegisterExpectedBallots(registrar, sid("S-open"), refsArg(open...)))
	openRec := storedSet(st, sid("S-open"))
	legacyBatch(t, st, bid("L"), sid("S-gone"), []string{imageOf("lô mồ côi")})

	ghost := imageOf("chưa ghi")
	must(t, c.RegisterExpectedBallots(registrar, sid("S-ghost"), refsArg(ghost)))
	ghostRoot := rootOf(t, ghost)

	// Mỗi phiếu dưới đây sai ở đúng một chỗ và mang transient của chính nó.
	bad := func(edit func(*ballot)) ballot {
		x := baseBallot()
		x.pseudoID, x.image = strings.Repeat("ef", pseudoIDSize), imageOf("phiếu khác")
		edit(&x)
		return x
	}
	onlyCommitExists := bad(func(x *ballot) { x.conf = "0.1000" })
	putState(t, st, "ballotcommit:"+onlyCommitExists.commitment(), map[string]string{"commit": onlyCommitExists.commitment()})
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
		"AttestEmptySet":              {{sid("E")}, {sid("S")}, {""}},
		"CommitBatch":                 {{bid("b"), sid("S"), "[]"}, {bid("L"), sid("S"), "x"}, {"", "", ""}},
		"GetBallotCommit":             {{b.commitment()}, {imageOf("không có")}, {"x"}},
		"ListUnbatchedRefs":           {{sid("S")}, {sid("S-open")}, {sid("không có")}, {"x"}},
		"LockExpectedSet":             {{sid("S-open"), "0", "x"}, {sid("S-open"), strconv.Itoa(openRec.Count), openRec.Root}, {sid("S"), "1", "x"}, {sid("không có"), "1", "x"}, {"x", "1", "x"}, {sid("S-ghost"), "1", ghostRoot}},
		"ProposeSupersedeExpectedSet": {{sid("S"), sid("S2"), refsArg(imageOf("mới")), "lý do"}, {sid("S"), sid("S-open"), "[]", ""}},
		"RecordBallot":                {{spare.pseudoID, spare.commitment()}},
		"RecordModelAnchor":           {{testImageSHA, testImageSHA}, {"x", "x"}},
		"RegisterExpectedBallots":     {{sid("S3"), refsArg(imageOf("mới"))}, {sid("S"), refsArg(imageOf("khác"))}, {sid("S4"), refsArg(b.commitment())}, {sid("S5"), "[]"}, {sid("S6"), refsArg(testImageSHA, testImageSHA)}, {sid("S7"), refsArg("x")}, {sid("S8"), "x"}, {"", "x"}},
		"RejectExpectedSet":           {{sid("S")}, {sid("không có")}, {""}},
		"VerifyBallot":                {{b.pseudoID}, {strings.Repeat("00", pseudoIDSize)}, {"x"}},
		"VerifyBatch":                 {{bid("b")}, {bid("L")}},
		"VerifySet":                   {{sid("S")}, {sid("không có")}, {"x"}},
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
		"không có commit", "không đọc được private data", "setID không đúng dạng", "refs phải là danh sách JSON", "số refs phải từ 1 đến",
		"không ở trạng thái PROPOSED", "không ở trạng thái LOCKED hoặc CLOSED", "tập đã tồn tại", "đã thuộc một tập khác", "không có tập",
		"count hoặc root không khớp", "không được trùng người đăng ký", "không có lô", "refs phải tăng dần", "chưa có ballotcommit",
	} {
		if !strings.Contains(strings.Join(texts, "\n"), reason) {
			t.Errorf("chưa đi qua nhánh lỗi %q", reason)
		}
	}
	if st.state["ballotcommit:"+spare.commitment()] == nil {
		t.Error("RecordBallot hợp lệ phải thành công một lần")
	}
	// Đối chứng (3.18): sổ cái giữ mã băm của định danh, không giữ định danh thô.
	for key, v := range st.state {
		if strings.Contains(string(v), "x509") || strings.Contains(string(v), "CN=") {
			t.Errorf("%s giữ định danh thô: %s", key, v)
		}
	}
	if storedSet(st, sid("S")).ApproverHash != hashOf("x509::CN=locker") {
		t.Error("sổ cái phải giữ mã băm người khóa thì đối chứng này mới có nghĩa")
	}
}

// ---- B02: nhiều lô rời nhau cho một expected set (A-AC-08, T-B02-01 đến T-B02-18) ----
// commitBatch là thân hàm chưa công khai của CommitBatch: CommitBatch vẫn bị tắt cho đến B03.

// sid, bid: ID dạng "mờ" giả lập, ổn định theo tag để test xác định được. Client thật phải sinh ngẫu nhiên.
func sid(tag string) string { return "set_" + imageOf(tag)[:32] }
func bid(tag string) string { return "batch_" + imageOf(tag)[:32] }

// hashOf: mã băm định danh, tính lại độc lập với main.go.
func hashOf(id string) string {
	h := sha256.Sum256([]byte("ballot-identity-v1:" + id))
	return hex.EncodeToString(h[:])
}

func taggedBallot(tag string) ballot {
	h := sha256.Sum256([]byte(tag))
	salt := sha256.Sum256([]byte("salt-" + tag))
	return ballot{pseudoID: hex.EncodeToString(h[:pseudoIDSize]), pred: "valid", conf: "0.9000", image: imageOf(tag), salt: string(salt[:saltSize])}
}

func storedSet(st *txState, setID string) (rec ExpectedSetRecord) {
	_ = json.Unmarshal(st.state["expectedset:"+setID], &rec)
	return rec
}

// lockStored khóa với đúng count và root đang lưu.
func (c *testCC) lockStored(ctx txCtx, setID string) error {
	rec := storedSet(ctx.GetStub().(fakeStub).st, setID)
	return c.LockExpectedSet(ctx, setID, rec.Count, rec.Root)
}
func (c *testCC) reject(ctx txCtx, setID string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.RejectExpectedSet(ctx, setID) })
}
func (c *testCC) batch(ctx txCtx, batchID, setID, refsJSON string) error {
	return runTx(ctx, func() error { return c.BallotChaincode.commitBatch(ctx, batchID, setID, refsJSON) })
}
func (c *testCC) verifySet(ctx txCtx, setID string) (v *SetVerification, err error) {
	err = runTx(ctx, func() error { v, err = c.BallotChaincode.VerifySet(ctx, setID); return err })
	return v, err
}
func (c *testCC) unbatched(ctx txCtx, setID string) (refs []string, err error) {
	err = runTx(ctx, func() error { refs, err = c.BallotChaincode.ListUnbatchedRefs(ctx, setID); return err })
	return refs, err
}

func rootOf(t *testing.T, refs ...string) string {
	t.Helper()
	root, err := merkle.Root(refs)
	must(t, err)
	return root
}

// b02Locked: một tập LOCKED có n phiếu đã ghi, r[0] < r[1] < ...
func b02Locked(t *testing.T, n int) (st *txState, c *testCC, officer *contractapi.TransactionContext, r []string) {
	t.Helper()
	st, c, officer = b01Ledger()
	return st, c, officer, setupLockedSet(t, st, c, sid("S"), n)
}

// wantEvent: nội dung đầy đủ của sự kiện cuối cùng (trừ giờ); reason rỗng.
func wantEvent(t *testing.T, st *txState, action, object, msp, role string) {
	t.Helper()
	var got map[string]string
	must(t, json.Unmarshal(st.events[len(st.events)-1].Payload, &got))
	want := map[string]string{"action": action, "object": object, "actorMsp": msp, "actorRole": role, "reason": "",
		"ts": got["ts"], "txId": "tx" + strconv.Itoa(st.txCounter)}
	if !reflect.DeepEqual(got, want) {
		t.Errorf("sự kiện: %v", got)
	}
}

func wantVerification(t *testing.T, st *txState, c *testCC, setID, status string, verified bool) {
	t.Helper()
	got, err := c.verifySet(ctxAs(st, mspCommission, ""), setID)
	if err != nil || got == nil || *got != (SetVerification{Status: status, Verified: verified}) {
		t.Errorf("VerifySet = %+v, %v; cần %s %v", got, err, status, verified)
	}
}

func wantUnbatched(t *testing.T, st *txState, c *testCC, setID string, want ...string) {
	t.Helper()
	got, err := c.unbatched(ctxAs(st, mspCountingBoard, roleCountingOfficer), setID)
	must(t, err)
	if got == nil || len(got) != len(want) || (len(want) > 0 && !reflect.DeepEqual(got, want)) {
		t.Errorf("ListUnbatchedRefs = %#v, cần %v", got, want)
	}
}

func TestB0201SeveralDisjointBatches(t *testing.T) {
	for _, order := range [][2]int{{0, 1}, {1, 0}} {
		st, c, officer, r := b02Locked(t, 5)
		parts := [2][]string{r[:3], r[3:]}
		ids := [2]string{bid("B1"), bid("B2")}
		before := string(st.state["expectedset:"+sid("S")])
		for n, i := range order {
			events, others := len(st.events), ledgerCopy(st)[0].(map[string]string)
			must(t, c.batch(officer, ids[i], sid("S"), refsArg(parts[i]...)))
			now := ledgerCopy(st)[0].(map[string]string)
			delete(now, "batch:"+ids[i])
			for _, ref := range parts[i] {
				delete(now, "refbatch:"+ref)
			}
			if !reflect.DeepEqual(now, others) {
				t.Error("lô chỉ được thêm batch: và refbatch: của chính nó")
			}
			wantEvent(t, st, "CommitBatch", "batch:"+ids[i], mspCountingBoard, roleCountingOfficer)
			if len(st.events) != events+1 || st.events[events].Name != "ballot.audit.CommitBatch" {
				t.Fatalf("phải có đúng một sự kiện cho mỗi lô: %v", st.events[events:])
			}
			for _, ref := range r {
				if strings.Contains(string(st.events[events].Payload), ref) {
					t.Error("sự kiện không được chứa ref")
				}
			}
			var rec BatchRecord
			must(t, json.Unmarshal(st.state["batch:"+ids[i]], &rec))
			want := BatchRecord{BatchID: ids[i], SetID: sid("S"), Refs: parts[i], Count: len(parts[i]),
				Root: rootOf(t, parts[i]...), RecorderHash: hashOf(mspCountingBoard + "/" + roleCountingOfficer)}
			if !reflect.DeepEqual(rec, want) {
				t.Errorf("bản ghi lô: %+v", rec)
			}
			for _, ref := range parts[i] {
				if string(st.state["refbatch:"+ref]) != `"`+ids[i]+`"` {
					t.Errorf("refbatch của %s: %q", ref, st.state["refbatch:"+ref])
				}
			}
			if n == 0 {
				wantUnbatched(t, st, c, sid("S"), parts[order[1]]...)
			} else {
				wantUnbatched(t, st, c, sid("S"))
			}
		}
		if string(st.state["expectedset:"+sid("S")]) != before {
			t.Error("bản ghi của tập không được đổi")
		}
		for _, id := range ids {
			if ok, err := c.VerifyBatch(officer, id); err != nil || !ok {
				t.Errorf("VerifyBatch = %v, %v", ok, err)
			}
		}
		wantVerification(t, st, c, sid("S"), setLocked, false)
	}
}

func TestB0202SetNeverChanges(t *testing.T) {
	for _, state := range []string{setProposed, setLocked, setRejected} {
		t.Run(state, func(t *testing.T) {
			st, c, officer := b01Ledger()
			supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
			r := recordBallots(t, st, c, "n", 3)
			must(t, c.RegisterExpectedBallots(officer, sid("S"), refsArg(r[:2]...)))
			switch state {
			case setLocked:
				must(t, c.lockStored(supervisor, sid("S")))
			case setRejected:
				must(t, c.reject(supervisor, sid("S")))
			}
			other := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "officer-a2")
			for _, who := range []txCtx{officer, other} {
				for _, refs := range [][]string{r[:2], r, r[2:]} {
					err := mustReject(t, st, func() error { return c.RegisterExpectedBallots(who, sid("S"), refsArg(refs...)) })
					if !strings.Contains(err.Error(), "tập đã tồn tại") {
						t.Errorf("phải bị từ chối vì setID đã dùng: %v", err)
					}
				}
			}
		})
	}
}

func TestB0203Limits(t *testing.T) {
	if maxSetRefsSyntheticTest != 100 || maxBatchRefsSyntheticTest != 20 {
		t.Fatalf("giới hạn: %d %d", maxSetRefsSyntheticTest, maxBatchRefsSyntheticTest)
	}
	file, err := parser.ParseFile(token.NewFileSet(), "main.go", nil, parser.ParseComments)
	must(t, err)
	doc := ""
	for _, decl := range file.Decls {
		if g, ok := decl.(*ast.GenDecl); ok && g.Tok == token.CONST {
			for _, spec := range g.Specs {
				if spec.(*ast.ValueSpec).Names[0].Name == "maxSetRefsSyntheticTest" {
					doc = g.Doc.Text()
				}
			}
		}
	}
	if !strings.Contains(doc, "synthetic test") || !strings.Contains(doc, "not benchmarked") {
		t.Errorf("chú thích của giới hạn: %q", doc)
	}

	st, c, officer := b01Ledger()
	r := recordBallots(t, st, c, "max", 100)
	over := append(append([]string{}, r...), imageOf("thứ 101"))
	sort.Strings(over)
	for name, refs := range map[string][]string{"0": {}, "101": over} {
		mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("over"+name), refsArg(refs...)) })
	}
	must(t, c.RegisterExpectedBallots(officer, sid("one"), refsArg(imageOf("một ref"))))
	must(t, c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)))
	must(t, c.lockStored(ctxAs(st, mspSupervisor, roleSupervisor), sid("S")))
	for _, refs := range [][]string{{}, r[:21]} {
		mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(refs...)) })
	}
	must(t, c.batch(officer, bid("1"), sid("S"), refsArg(r[:1]...)))
	must(t, c.batch(officer, bid("20"), sid("S"), refsArg(r[1:21]...)))

	st, c, officer, r = b02Locked(t, 100) // sổ cái mới: chia hết 100 = 20 x 5
	for i := 0; i < 100; i += 20 {
		must(t, c.batch(officer, bid(strconv.Itoa(i)), sid("S"), refsArg(r[i:i+20]...)))
	}
	wantUnbatched(t, st, c, sid("S"))
}

func TestB0204NoOverlapNoFreeChoice(t *testing.T) {
	st, c, officer, r := b02Locked(t, 6)
	must(t, c.batch(officer, bid("B1"), sid("S"), refsArg(r[1], r[2])))
	for name, refs := range map[string][]string{
		"dùng lại r3": {r[2], r[3]}, "dùng lại r2": {r[1]}, "hở r1 r4": {r[0], r[3]},
		"hở r4 r6": {r[3], r[5]}, "sai thứ tự": {r[4], r[3]}, "lặp": {r[3], r[3]},
	} {
		t.Run(name, func(t *testing.T) {
			mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(refs...)) })
		})
	}
	// Ref ngoài tập, và đoạn chạy quá cuối tập.
	outside := recordBallots(t, st, c, "ngoài", 1)[0]
	for _, refs := range [][]string{{outside}, sorted(r[5], outside)} {
		mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(refs...)) })
	}
	// Ref mới đứng trước một ref đã dùng: kiểm tra trùng phải xét mọi ref, không chỉ ref đầu.
	mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(r[0], r[1])) })
	// Bắt đầu ở ref cuối của tập bốn ref và chạy quá cuối tập.
	four := setupLockedSet(t, st, c, sid("four"), 4)
	err := mustReject(t, st, func() error {
		return c.batch(officer, bid("x"), sid("four"), refsArg(four[3], strings.Repeat("f", 64)))
	})
	if !strings.Contains(err.Error(), "không thuộc tập") {
		t.Errorf("lỗi: %v", err)
	}
	must(t, c.batch(officer, bid("B2"), sid("S"), refsArg(r[0])))
	must(t, c.batch(officer, bid("B3"), sid("S"), refsArg(r[3:]...)))
	wantUnbatched(t, st, c, sid("S"))
}

func sorted(refs ...string) []string { sort.Strings(refs); return refs }

func TestB0205LockOfExactSnapshot(t *testing.T) {
	st, c, officer := b01Ledger()
	balls := []ballot{taggedBallot("a"), taggedBallot("b"), taggedBallot("c")}
	sort.Slice(balls, func(i, j int) bool { return balls[i].commitment() < balls[j].commitment() })
	r := []string{balls[0].commitment(), balls[1].commitment(), balls[2].commitment()}
	must(t, balls[0].send(st, c, officer))
	must(t, balls[1].send(st, c, officer))
	must(t, c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)))
	root := rootOf(t, r...)
	lock := func(id string, count int, root string) func() error {
		return func() error {
			return c.LockExpectedSet(ctxAsID(st, mspSupervisor, roleSupervisor, id), sid("S"), count, root)
		}
	}
	for name, call := range map[string]func() error{
		"count 2":      lock("sup", 2, root),
		"count 4":      lock("sup", 4, root),
		"root khác":    lock("sup", 3, rootOf(t, r[:2]...)),
		"root chữ hoa": lock("sup", 3, strings.ToUpper(root)),
		"thiếu phiếu":  lock("sup", 3, root),
	} {
		reason := "count hoặc root không khớp"
		if name == "thiếu phiếu" {
			reason = "chưa có ballotcommit"
		}
		t.Run(name, func(t *testing.T) {
			if err := mustReject(t, st, call); !strings.Contains(err.Error(), reason) {
				t.Errorf("lỗi: %v", err)
			}
		})
	}
	must(t, balls[2].send(st, c, officer))
	mustReject(t, st, lock(mspCountingBoard+"/"+roleCountingOfficer, 3, root)) // cùng định danh người đăng ký
	if setStatus(t, st, sid("S")) != setProposed {
		t.Fatal("tập phải còn PROPOSED")
	}
	before, events := storedSet(st, sid("S")), len(st.events)
	others := ledgerCopy(st)[0].(map[string]string)
	must(t, lock("sup", 3, root)())
	wantEvent(t, st, "LockExpectedSet", "expectedset:"+sid("S"), mspSupervisor, roleSupervisor)
	now := ledgerCopy(st)[0].(map[string]string)
	delete(others, "expectedset:"+sid("S"))
	delete(now, "expectedset:"+sid("S"))
	if !reflect.DeepEqual(now, others) {
		t.Error("khóa tập không được đổi khóa khác, kể cả refowner")
	}
	want := before
	want.Status, want.ApproverHash, want.ApprovalTxID = setLocked, hashOf("sup"), "tx"+strconv.Itoa(st.txCounter)
	if got := storedSet(st, sid("S")); !reflect.DeepEqual(got, want) {
		t.Errorf("tập sau khi khóa: %+v", got)
	}
	if len(st.events) != events+1 {
		t.Error("phải có đúng một sự kiện")
	}
	mustReject(t, st, lock("sup", 3, root))
}

func TestB0206BatchRefsMustBeInLockedSetAndRecorded(t *testing.T) {
	st, c, officer, r := b02Locked(t, 2)
	outside := recordBallots(t, st, c, "ngoài", 1)[0]
	for _, refs := range []string{refsArg(outside), "[]", "null"} {
		mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refs) })
	}
	notMember := mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(outside)) })
	if !strings.Contains(notMember.Error(), "không thuộc tập") {
		t.Errorf("lỗi: %v", notMember)
	}
	delete(st.state, "ballotcommit:"+r[1]) // ghi thẳng: khóa hợp lệ không thể tạo ra tập như thế này
	err := mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(r...)) })
	if !strings.Contains(err.Error(), "chưa có ballotcommit") {
		t.Errorf("lỗi: %v", err)
	}
}

func TestB0207OnlyIdenticalRepeatSucceeds(t *testing.T) {
	st, c, officer, r := b02Locked(t, 3)
	other := setupLockedSet(t, st, c, sid("T"), 2)
	must(t, c.batch(officer, bid("L"), sid("S"), refsArg(r[:2]...)))
	before := ledgerCopy(st)
	must(t, c.batch(officer, bid("L"), sid("S"), refsArg(r[:2]...)))
	if st.tx.puts+st.tx.dels+st.tx.privPuts+st.tx.setEvents != 0 || !reflect.DeepEqual(before, ledgerCopy(st)) {
		t.Error("lần gửi lại giống hệt không được ghi gì")
	}
	for _, tc := range []struct {
		set  string
		refs []string
	}{{sid("S"), r[:1]}, {sid("S"), r}, {sid("S"), r[2:]}, {sid("T"), other}, {sid("T"), r[:2]}} {
		err := mustReject(t, st, func() error { return c.batch(officer, bid("L"), tc.set, refsArg(tc.refs...)) })
		if !strings.Contains(err.Error(), "batchID đã được dùng") {
			t.Errorf("lỗi: %v", err)
		}
	}
}

func TestB0208IncompleteSetNotVerified(t *testing.T) {
	st, c, officer, r := b02Locked(t, 3)
	must(t, c.batch(officer, bid("L"), sid("S"), refsArg(r[0])))
	rec := storedSet(st, sid("S"))
	rec.Status = setClosed // ghi thẳng: B02 chưa có hàm đóng
	putState(t, st, "expectedset:"+sid("S"), rec)
	wantVerification(t, st, c, sid("S"), setClosed, false)
	wantUnbatched(t, st, c, sid("S"), r[1], r[2])
}

func TestB0209RejectionBeforeLock(t *testing.T) {
	st, c, officer := b01Ledger()
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	r := recordBallots(t, st, c, "r", 3)
	foreign := recordBallots(t, st, c, "f", 2)
	must(t, c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)))
	must(t, c.RegisterExpectedBallots(officer, sid("F"), refsArg(foreign...)))
	for _, who := range everyIdentity() {
		if who.msp != mspSupervisor || who.role != roleSupervisor {
			t.Run(who.id, func(t *testing.T) {
				mustReject(t, st, func() error { return c.reject(ctxAsID(st, who.msp, who.role, who.id), sid("S")) })
			})
		}
	}
	want := ledgerCopy(st)[0].(map[string]string)
	rec, events := storedSet(st, sid("S")), len(st.events)
	must(t, c.reject(supervisor, sid("S")))
	wantEvent(t, st, "RejectExpectedSet", "expectedset:"+sid("S"), mspSupervisor, roleSupervisor)
	rec.Status = setRejected
	if got := storedSet(st, sid("S")); !reflect.DeepEqual(got, rec) {
		t.Errorf("chỉ status được đổi: %+v", got)
	}
	got := ledgerCopy(st)[0].(map[string]string)
	for _, ref := range r {
		delete(want, "refowner:"+ref)
	}
	delete(want, "expectedset:"+sid("S"))
	delete(got, "expectedset:"+sid("S"))
	if !reflect.DeepEqual(got, want) {
		t.Errorf("khóa khác phải giữ nguyên, refowner của S phải bị xóa: %v", got)
	}
	if len(st.events) != events+1 || st.events[events].Name != "ballot.audit.RejectExpectedSet" {
		t.Errorf("sự kiện: %v", st.events[events:])
	}

	must(t, c.RegisterExpectedBallots(officer, sid("S2"), refsArg(r...)))
	before := storedSet(st, sid("S2"))
	must(t, c.lockStored(supervisor, sid("S2")))
	after := storedSet(st, sid("S2"))
	before.Status, before.ApproverHash, before.ApprovalTxID = setLocked, after.ApproverHash, after.ApprovalTxID
	if !reflect.DeepEqual(after, before) || after.ApproverHash == "" || after.ApprovalTxID == "" {
		t.Errorf("khóa chỉ đổi status, approverHash, approvalTxId: %+v", after)
	}
	for name, status := range map[string]string{"C": setClosed, "P": setSuperseded} {
		x := storedSet(st, sid("F"))
		x.SetID, x.Status = sid(name), status
		putState(t, st, "expectedset:"+sid(name), x)
	}
	mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("S"), refsArg(imageOf("mới"))) })
	for name, id := range map[string]string{"REJECTED": sid("S"), "LOCKED": sid("S2"), "unknown": sid("không có"), "CLOSED": sid("C"), "SUPERSEDED": sid("P")} {
		t.Run(name, func(t *testing.T) {
			mustReject(t, st, func() error { return c.reject(supervisor, id) })
			if name != "LOCKED" {
				mustReject(t, st, func() error { return c.lockStored(supervisor, id) })
			}
		})
	}
}

// badIDs: các giá trị không đúng dạng prefix + 32 ký tự hex chữ thường.
func badIDs(prefix string) []string {
	h := strings.Repeat("a", 32)
	return []string{"", prefix, prefix + h[1:], prefix + h + "a", prefix + strings.ToUpper(h), h, "x" + prefix + h,
		prefix + h + "\n", "station12-blank", prefix + "x/../ballotcommit:y", prefix + "x", strings.Repeat("a", 65),
		prefix + h[1:] + " ", prefix + h[1:] + "/", prefix + h[1:] + ":", prefix + h[1:] + "é", "prop_" + h}
}

// wantFormatError: lỗi định dạng, không lặp lại ID sai. Riêng prefix trần được phép xuất hiện trong mẫu yêu cầu.
func wantFormatError(t *testing.T, err error, name, id, prefix string) {
	t.Helper()
	if !strings.Contains(err.Error(), name+" không đúng dạng") || (id != "" && id != prefix && strings.Contains(err.Error(), id)) {
		t.Errorf("%q: %v", id, err)
	}
}

func TestB0210SetIDAndRefsFormat(t *testing.T) {
	st, c, officer, r := b02Locked(t, 2)
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	for _, id := range badIDs("set_") {
		for _, call := range []func() error{
			func() error { return c.RegisterExpectedBallots(officer, id, refsArg(imageOf("mới"))) },
			func() error { return c.lockStored(supervisor, id) },
			func() error { return c.reject(supervisor, id) },
			func() error { return c.batch(officer, bid("x"), id, refsArg(r...)) },
			func() error { _, err := c.verifySet(officer, id); return err },
			func() error { _, err := c.unbatched(officer, id); return err },
		} {
			// Ghi thẳng một tập dưới khóa sai: chỉ kiểm tra định dạng mới từ chối được.
			rec := storedSet(st, sid("S"))
			rec.SetID = id
			putState(t, st, "expectedset:"+id, rec)
			wantFormatError(t, mustReject(t, st, call), "setID", id, "set_")
		}
	}
	a, b := imageOf("a"), imageOf("b")
	if a > b {
		a, b = b, a
	}
	for name, refs := range map[string]string{
		"sai thứ tự": refsArg(b, a), "lặp": refsArg(a, a), "chữ hoa": refsArg(strings.ToUpper(a)),
		"63 ký tự": refsArg(a[1:]), "không phải JSON": "x", "không phải danh sách": `"` + a + `"`, "số": "[12345]",
	} {
		t.Run(name, func(t *testing.T) {
			for _, call := range []func() error{
				func() error { return c.RegisterExpectedBallots(officer, sid("new"), refs) },
				func() error { return c.batch(officer, bid("x"), sid("S"), refs) },
			} {
				if err := mustReject(t, st, call); strings.Contains(err.Error(), "12345") || strings.Contains(err.Error(), a[1:]) {
					t.Errorf("lỗi lặp lại dữ liệu nhận được: %v", err)
				}
			}
		})
	}
}

func TestB0211NoRawIdentity(t *testing.T) {
	st, c, _ := b01Ledger()
	officer := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "x509::CN=officer")
	supervisor := ctxAsID(st, mspSupervisor, roleSupervisor, "x509::CN=supervisor")
	r := recordBallots(t, st, c, "n", 2)
	gone := recordBallots(t, st, c, "g", 1)
	events := len(st.events)
	must(t, c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)))
	must(t, c.RegisterExpectedBallots(officer, sid("G"), refsArg(gone...)))
	must(t, c.lockStored(supervisor, sid("S")))
	must(t, c.reject(supervisor, sid("G")))
	must(t, c.batch(officer, bid("L"), sid("S"), refsArg(r...)))

	for _, text := range publicTexts(st) {
		if strings.Contains(text, "x509") || strings.Contains(text, "CN=") || strings.Contains(text, mspCountingBoard+"/") {
			t.Errorf("định danh thô: %s", text)
		}
	}
	secrets := append([]string{hashOf("x509::CN=officer"), hashOf("x509::CN=supervisor"), "x509"}, append(r, gone...)...)
	var texts []string
	for _, e := range st.events[events:] {
		texts = append(texts, e.Name+string(e.Payload))
	}
	for _, call := range []func() error{
		func() error { return c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)) },
		func() error { return c.RegisterExpectedBallots(officer, sid("T"), refsArg(r[0])) },
		func() error { return c.lockStored(supervisor, sid("S")) },
		func() error { return c.reject(supervisor, sid("S")) },
		func() error { return c.batch(officer, bid("2"), sid("S"), refsArg(r[0])) },
		func() error { _, err := c.verifySet(officer, sid("không có")); return err },
		func() error { _, err := c.unbatched(officer, sid("G")); return err },
		func() error { _, err := c.VerifyBatch(officer, r[0]); return err },
	} {
		texts = append(texts, mustReject(t, st, call).Error())
	}
	for _, text := range texts {
		for _, secret := range secrets {
			if strings.Contains(text, secret) {
				t.Errorf("lộ %q: %s", secret, text)
			}
		}
	}
	for key, want := range map[string][]string{
		"expectedset:" + sid("S"): {"approvalTxId", "approverHash", "count", "reasonCode", "recorderHash", "refs", "root", "setId", "status", "supersedes"},
		"batch:" + bid("L"):       {"batchId", "count", "recorderHash", "refs", "root", "setId"},
	} {
		var fields map[string]interface{}
		must(t, json.Unmarshal(st.state[key], &fields))
		var got []string
		for k := range fields {
			got = append(got, k)
		}
		sort.Strings(got)
		if !reflect.DeepEqual(got, want) {
			t.Errorf("%s có trường %v", key, got)
		}
	}
	rec := storedSet(st, sid("S"))
	if rec.RecorderHash != hashOf("x509::CN=officer") || rec.ApproverHash != hashOf("x509::CN=supervisor") {
		t.Errorf("mã băm định danh: %+v", rec)
	}
}

// Phần "không ghi trước khi từ chối" của T-B02-12 nằm trong mustReject, dùng ở mọi ca bị từ chối.
func TestB0212NoPrivateAccessAndNoLogging(t *testing.T) {
	st, c, officer := b01Ledger()
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	r := recordBallots(t, st, c, "n", 2)
	gone := recordBallots(t, st, c, "g", 1)
	private := func(call func() error) {
		t.Helper()
		must(t, call())
		if st.tx.privGets+st.tx.privPuts != 0 {
			t.Errorf("chạm vào private collection: %+v", st.tx)
		}
	}
	private(func() error { return c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)) })
	private(func() error { return c.RegisterExpectedBallots(officer, sid("G"), refsArg(gone...)) })
	private(func() error { return c.lockStored(supervisor, sid("S")) })
	private(func() error { return c.reject(supervisor, sid("G")) })
	private(func() error { return c.batch(officer, bid("L"), sid("S"), refsArg(r...)) })
	private(func() error { _, err := c.VerifyBatch(officer, bid("L")); return err })
	private(func() error { _, err := c.verifySet(officer, sid("S")); return err })
	private(func() error { _, err := c.unbatched(officer, sid("S")); return err })

	fset := token.NewFileSet()
	file, err := parser.ParseFile(fset, "main.go", nil, 0)
	must(t, err)
	for _, imp := range file.Imports {
		if strings.HasPrefix(imp.Path.Value, `"log`) {
			t.Errorf("import %s", imp.Path.Value)
		}
	}
	ast.Inspect(file, func(n ast.Node) bool {
		if call, ok := n.(*ast.CallExpr); ok {
			var src strings.Builder
			must(t, printer.Fprint(&src, fset, call.Fun))
			if f := src.String(); f == "print" || f == "println" || strings.HasPrefix(f, "fmt.Print") || strings.HasPrefix(f, "fmt.Fprint") {
				t.Errorf("in ra: %s", f)
			}
		}
		return true
	})
}

func TestB0213WhoMayBatchAndWhichSet(t *testing.T) {
	st, c, officer, r := b02Locked(t, 3)
	must(t, c.batch(officer, bid("L"), sid("S"), refsArg(r[0])))
	for _, who := range everyIdentity() {
		if who.msp == mspCountingBoard && who.role == roleCountingOfficer {
			continue
		}
		t.Run(who.id, func(t *testing.T) {
			ctx := ctxAsID(st, who.msp, who.role, who.id)
			mustReject(t, st, func() error { return c.batch(ctx, bid("new"), sid("S"), refsArg(r[1])) })
			mustReject(t, st, func() error { return c.batch(ctx, bid("L"), sid("S"), refsArg(r[0])) })
		})
	}
	second := ctxAsID(st, mspCountingBoard, roleCountingOfficer, "officer-a2")
	must(t, c.batch(second, bid("L"), sid("S"), refsArg(r[0])))
	must(t, c.batch(second, bid("new"), sid("S"), refsArg(r[1])))

	mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("không có"), refsArg(r[2])) })
	for _, status := range []string{setProposed, setRejected, setSuperseded, setClosed} {
		t.Run(status, func(t *testing.T) {
			rec := storedSet(st, sid("S"))
			rec.Status = status
			putState(t, st, "expectedset:"+sid("S"), rec)
			err := mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("S"), refsArg(r[2])) })
			if !strings.Contains(err.Error(), "không ở trạng thái LOCKED") {
				t.Errorf("lỗi: %v", err)
			}
		})
	}
}

func TestB0214BatchIDFormat(t *testing.T) {
	st, c, officer, r := b02Locked(t, 1)
	for _, id := range badIDs("batch_") {
		wantFormatError(t, mustReject(t, st, func() error { return c.batch(officer, id, sid("S"), refsArg(r...)) }), "batchID", id, "batch_")
	}
}

func TestB0215Verification(t *testing.T) {
	st, c, officer, r := b02Locked(t, 4)
	must(t, c.batch(officer, bid("1"), sid("S"), refsArg(r[:2]...)))
	must(t, c.batch(officer, bid("2"), sid("S"), refsArg(r[2:]...)))
	closed := storedSet(st, sid("S"))
	closed.Status = setClosed
	putState(t, st, "expectedset:"+sid("S"), closed)
	var good BatchRecord
	must(t, json.Unmarshal(st.state["batch:"+bid("1")], &good))
	pristine := map[string][]byte{}
	for k, v := range st.state {
		pristine[k] = v
	}
	batchIs := func(want bool) {
		t.Helper()
		if ok, err := c.VerifyBatch(officer, bid("1")); err != nil || ok != want {
			t.Errorf("VerifyBatch = %v, %v", ok, err)
		}
	}
	batchIs(true)
	wantVerification(t, st, c, sid("S"), setClosed, true)

	// change sửa một chỗ; set = false: lỗi chỉ ở bản ghi mà VerifySet không đọc tới.
	change := func(name string, batch, set bool, edit func()) {
		t.Run(name, func(t *testing.T) {
			edit()
			batchIs(batch)
			wantVerification(t, st, c, sid("S"), setClosed, set)
			st.state = map[string][]byte{}
			for k, v := range pristine {
				st.state[k] = v
			}
		})
	}
	putBatch := func(edit func(*BatchRecord)) func() {
		return func() {
			bad := good
			edit(&bad)
			putState(t, st, "batch:"+bid("1"), bad)
		}
	}
	change("root của lô", false, false, putBatch(func(b *BatchRecord) { b.Root = imageOf("sai") }))
	change("count của lô", false, false, putBatch(func(b *BatchRecord) { b.Count++ }))
	change("refs của lô", false, false, putBatch(func(b *BatchRecord) { b.Refs = r[:1] }))
	change("ref ngoài tập", false, false, putBatch(func(b *BatchRecord) {
		b.Refs, b.Count, b.Root = []string{imageOf("lạ")}, 1, rootOf(t, imageOf("lạ"))
		putState(t, st, "ballotcommit:"+imageOf("lạ"), BallotCommitRecord{})
		putState(t, st, "refbatch:"+imageOf("lạ"), bid("1"))
	}))
	change("ref lặp trong lô", false, false, putBatch(func(b *BatchRecord) {
		b.Refs, b.Root = []string{r[0], r[0]}, rootOf(t, r[0], r[0])
	}))
	change("lô rỗng", false, false, putBatch(func(b *BatchRecord) { b.Refs, b.Count, b.Root = []string{}, 0, "" }))
	change("lô của tập khác", true, false, putBatch(func(b *BatchRecord) {
		b.SetID = sid("T")
		other := closed
		other.SetID = sid("T")
		putState(t, st, "expectedset:"+sid("T"), other)
	}))
	change("tập của lô không có", false, false, putBatch(func(b *BatchRecord) { b.SetID = sid("không có") }))
	change("một refbatch", false, false, func() { putState(t, st, "refbatch:"+r[1], bid("2")) })
	change("thiếu refbatch", false, false, func() { delete(st.state, "refbatch:"+r[1]) })
	change("thiếu lô", true, false, func() { delete(st.state, "batch:"+bid("2")) })
	change("thiếu ballotcommit", false, false, func() { delete(st.state, "ballotcommit:"+r[0]) })
	change("thiếu ballotcommit của ref không lô nào liệt kê", false, false, func() {
		delete(st.state, "ballotcommit:"+r[0])
		putState(t, st, "refbatch:"+r[0], bid("2"))
		putState(t, st, "refbatch:"+r[1], bid("2")) // không ref nào còn dẫn tới lô 1
	})
	putSet := func(edit func(*ExpectedSetRecord)) func() {
		return func() {
			bad := closed
			edit(&bad)
			putState(t, st, "expectedset:"+sid("S"), bad)
		}
	}
	change("root của tập", true, false, putSet(func(s *ExpectedSetRecord) { s.Root = imageOf("sai") }))
	change("count của tập", true, false, putSet(func(s *ExpectedSetRecord) { s.Count++ }))
	change("count 0 root rỗng mà có refs", true, false, putSet(func(s *ExpectedSetRecord) { s.Count, s.Root = 0, "" }))
	change("ref lặp trong tập", false, false, // lô không còn là đoạn liền nhau của tập
		putSet(func(s *ExpectedSetRecord) {
			s.Refs = []string{r[0], r[0], r[1], r[2], r[3]}
			s.Count, s.Root = 5, rootOf(t, s.Refs...)
		}))

	putState(t, st, "expectedset:"+sid("E"), ExpectedSetRecord{SetID: sid("E"), Refs: []string{}, Status: setClosed})
	wantVerification(t, st, c, sid("E"), setClosed, true)
	for name, rec := range map[string]ExpectedSetRecord{"E1": {Count: 1}, "E2": {Root: imageOf("x")}} {
		rec.SetID, rec.Refs, rec.Status = sid(name), []string{}, setClosed
		putState(t, st, "expectedset:"+sid(name), rec)
		wantVerification(t, st, c, sid(name), setClosed, false)
	}
	for _, call := range []func() error{
		func() error { _, err := c.VerifyBatch(officer, bid("không có")); return err },
		func() error { _, err := c.verifySet(officer, sid("không có")); return err },
	} {
		mustReject(t, st, call)
	}
}

// TestQ321BidirectionalMembership: refbatch của mỗi ref phải trỏ tới một lô thật sự chứa ref đó.
func TestQ321BidirectionalMembership(t *testing.T) {
	for _, tc := range []struct {
		name            string
		lot1, lot2, set bool // kết quả cần có của VerifyBatch cho hai lô và của VerifySet
		edit            func(t *testing.T, st *txState, r []string)
	}{
		{"T-Q321-01 hai chiều khớp nhau", true, true, true, func(*testing.T, *txState, []string) {}},
		{"T-Q321-02 lô không chứa ref", true, true, false, func(t *testing.T, st *txState, r []string) {
			legacyBatch(t, st, bid("1"), sid("S"), r[:1]) // refbatch của r[1] vẫn trỏ tới lô 1
		}},
		{"T-Q321-03 ref nằm ở lô khác", true, false, false, func(t *testing.T, st *txState, r []string) {
			putState(t, st, "refbatch:"+r[2], bid("1"))
		}},
		{"T-Q321-04 thiếu refbatch", true, false, false, func(t *testing.T, st *txState, r []string) {
			delete(st.state, "refbatch:"+r[2])
		}},
		{"T-Q321-05 ref đầu tiên trỏ sai", true, true, false, func(t *testing.T, st *txState, r []string) {
			legacyBatch(t, st, bid("1"), sid("S"), r[1:2])
			putState(t, st, "refbatch:"+r[0], bid("2"))
		}},
		{"T-Q321-05 mọi ref trỏ tới một lô chỉ có một ref", true, false, false, func(t *testing.T, st *txState, r []string) {
			legacyBatch(t, st, bid("1"), sid("S"), r[:1])
			putState(t, st, "refbatch:"+r[2], bid("1"))
		}},
		{"T-Q321-05 hai refbatch đổi chỗ", false, false, false, func(t *testing.T, st *txState, r []string) {
			putState(t, st, "refbatch:"+r[1], bid("2"))
			putState(t, st, "refbatch:"+r[2], bid("1"))
		}},
	} {
		t.Run(tc.name, func(t *testing.T) {
			st, c, officer, r := b02Locked(t, 3)
			must(t, c.batch(officer, bid("1"), sid("S"), refsArg(r[:2]...)))
			must(t, c.batch(officer, bid("2"), sid("S"), refsArg(r[2:]...)))
			closed := storedSet(st, sid("S"))
			closed.Status = setClosed // chưa hàm nào đóng được tập: ghi thẳng vào stub
			putState(t, st, "expectedset:"+sid("S"), closed)
			tc.edit(t, st, r)
			for id, want := range map[string]bool{bid("1"): tc.lot1, bid("2"): tc.lot2} {
				if ok, err := c.VerifyBatch(officer, id); err != nil || ok != want {
					t.Errorf("VerifyBatch(%s) = %v, %v; cần %v", id, ok, err, want)
				}
			}
			before := ledgerCopy(st)
			wantVerification(t, st, c, sid("S"), setClosed, tc.set)
			wantVerification(t, st, c, sid("S"), setClosed, tc.set) // lần hai: cùng kết quả
			if n := st.tx.puts + st.tx.dels + st.tx.privPuts + st.tx.setEvents; n != 0 || !reflect.DeepEqual(ledgerCopy(st), before) {
				t.Errorf("VerifySet phải chỉ đọc; số lần thử ghi: %d", n)
			}
		})
	}
}

func TestB0216MissingRefs(t *testing.T) {
	st, c, officer, r := b02Locked(t, 2)
	for _, who := range everyIdentity() {
		t.Run(who.id, func(t *testing.T) {
			ctx := ctxAsID(st, who.msp, who.role, who.id)
			if (who.msp == mspCountingBoard && who.role == roleCountingOfficer) || (who.msp == mspSupervisor && who.role == roleSupervisor) {
				got, err := c.unbatched(ctx, sid("S"))
				if err != nil || !reflect.DeepEqual(got, r) {
					t.Errorf("ListUnbatchedRefs = %v, %v", got, err)
				}
				return
			}
			mustReject(t, st, func() error { _, err := c.unbatched(ctx, sid("S")); return err })
		})
	}
	must(t, c.batch(officer, bid("L"), sid("S"), refsArg(r...)))
	rec := storedSet(st, sid("S"))
	for _, status := range []string{setLocked, setClosed} {
		rec.Status = status
		putState(t, st, "expectedset:"+sid("S"), rec)
		wantUnbatched(t, st, c, sid("S"))
	}
	for _, status := range []string{setProposed, setRejected, setSuperseded, "unknown"} {
		rec.Status = status
		id := sid("S")
		putState(t, st, "expectedset:"+id, rec)
		if status == "unknown" {
			id = sid("không có")
		}
		mustReject(t, st, func() error { _, err := c.unbatched(officer, id); return err })
	}
}

func TestB0217ReadSet(t *testing.T) {
	st, c, officer := b01Ledger()
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)
	r := recordBallots(t, st, c, "n", 2)
	gone := recordBallots(t, st, c, "g", 1)
	reads := func(call func() error, keys ...string) {
		t.Helper()
		must(t, call())
		for _, key := range keys {
			found := false
			for _, k := range st.tx.reads {
				found = found || k == key
			}
			if !found {
				t.Errorf("không đọc %s: %v", key, st.tx.reads)
			}
		}
	}
	set := "expectedset:" + sid("S")
	reads(func() error { return c.RegisterExpectedBallots(officer, sid("S"), refsArg(r...)) }, set, "refowner:"+r[0], "refowner:"+r[1])
	must(t, c.RegisterExpectedBallots(officer, sid("G"), refsArg(gone...)))
	reads(func() error { return c.lockStored(supervisor, sid("S")) }, set, "ballotcommit:"+r[0], "ballotcommit:"+r[1])
	reads(func() error { return c.reject(supervisor, sid("G")) }, "expectedset:"+sid("G"))
	reads(func() error { return c.batch(officer, bid("L"), sid("S"), refsArg(r...)) },
		"batch:"+bid("L"), set, "ballotcommit:"+r[0], "ballotcommit:"+r[1], "refbatch:"+r[0], "refbatch:"+r[1])
}

func TestB0218Registration(t *testing.T) {
	for _, who := range everyIdentity() {
		t.Run(who.id, func(t *testing.T) {
			st, c, officer := b01Ledger()
			r := recordBallots(t, st, c, "n", 3)
			ctx := ctxAsID(st, who.msp, who.role, who.id)
			register := func() error { return c.RegisterExpectedBallots(ctx, sid("S"), refsArg(r...)) }
			if who.msp != mspCountingBoard || who.role != roleCountingOfficer {
				mustReject(t, st, register)
				return
			}
			events := len(st.events)
			must(t, register())
			wantEvent(t, st, "RegisterExpectedBallots", "expectedset:"+sid("S"), mspCountingBoard, roleCountingOfficer)
			want := ExpectedSetRecord{SetID: sid("S"), Refs: r, Count: 3, Root: rootOf(t, r...), Status: setProposed, RecorderHash: hashOf(who.id)}
			if got := storedSet(st, sid("S")); !reflect.DeepEqual(got, want) {
				t.Errorf("bản ghi: %+v", got)
			}
			for _, ref := range r {
				if string(st.state["refowner:"+ref]) != `"`+sid("S")+`"` {
					t.Errorf("refowner của %s: %q", ref, st.state["refowner:"+ref])
				}
			}
			if len(st.events) != events+1 || st.events[events].Name != "ballot.audit.RegisterExpectedBallots" {
				t.Errorf("sự kiện: %v", st.events[events:])
			}
			fresh := imageOf("mới")
			for _, refs := range [][]string{{r[0]}, {r[1]}, {r[2]}, sorted(fresh, r[2])} {
				err := mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, sid("T"), refsArg(refs...)) })
				if !strings.Contains(err.Error(), "tập khác") {
					t.Errorf("lỗi: %v", err)
				}
			}
		})
	}
}

// ---- H-09: kiểm đầu vào và lô chặt hơn, private write cần hai tổ chức ----

func TestH09CollectionEndorsementPolicy(t *testing.T) {
	raw, err := os.ReadFile("collections.json")
	must(t, err)
	var colls []struct {
		Name, Policy      string
		EndorsementPolicy struct{ SignaturePolicy string }
	}
	must(t, json.Unmarshal(raw, &colls))
	if len(colls) != 1 || colls[0].Name != privateColl || colls[0].Policy != "OR('Org2MSP.member','Org3MSP.member')" {
		t.Fatalf("collection: %+v", colls)
	}
	if got := colls[0].EndorsementPolicy.SignaturePolicy; got != "AND('Org2MSP.peer','Org3MSP.peer')" {
		t.Errorf("endorsementPolicy = %q", got)
	}
}

func TestH09RefsTextLimit(t *testing.T) {
	limit := maxSetRefsSyntheticTest * 80
	one := refsArg(imageOf("một"))
	padded := func(n int) string { return one + strings.Repeat(" ", n-len(one)) }
	if _, err := parseRefs(padded(limit)); err != nil {
		t.Errorf("đối chứng, đúng giới hạn: %v", err)
	}
	for name, text := range map[string]string{"dài hơn 1": padded(limit + 1), "hỏng và quá dài": strings.Repeat("x", limit+1)} {
		if _, err := parseRefs(text); err == nil || !strings.Contains(err.Error(), "refsJSON dài quá") {
			t.Errorf("%s: %v", name, err)
		}
	}
}

func TestH09BatchLimitCheckedFirst(t *testing.T) {
	st, c, officer := b01Ledger()
	var refs []string
	for i := 0; i <= maxBatchRefsSyntheticTest; i++ {
		refs = append(refs, imageOf("ref "+strconv.Itoa(i)))
	}
	sort.Strings(refs)
	for _, tc := range []struct {
		n    int
		want string
	}{{maxBatchRefsSyntheticTest, "không có tập"}, {maxBatchRefsSyntheticTest + 1, "số refs phải từ 1 đến 20"}} {
		err := mustReject(t, st, func() error { return c.batch(officer, bid("x"), sid("không có"), refsArg(refs[:tc.n]...)) })
		if !strings.Contains(err.Error(), tc.want) {
			t.Errorf("%d ref: %v", tc.n, err)
		}
	}
}

func TestH09RecordIsReadStrictly(t *testing.T) {
	good := baseBallot()
	body := string(recordJSON(good.pred, good.conf, good.image))
	send := func(record string) (error, *txState) {
		st, c, officer := b01Ledger()
		st.transient = map[string][]byte{"salt": []byte(good.salt), "record": []byte(record)}
		return c.RecordBallot(officer, good.pseudoID, good.commitment()), st
	}
	if err, _ := send(body + " \n"); err != nil {
		t.Errorf("đối chứng, khoảng trắng sau object: %v", err)
	}
	for name, record := range map[string]string{
		"trường lạ":      strings.Replace(body, "{", `{"zzExtra":"zzValue",`, 1),
		"object thứ hai": body + "{}",
		"chữ thừa":       body + " zzValue",
		"rỗng":           "",
		"ngoặc thừa":     body + "}",
	} {
		err, st := send(record)
		if err == nil || !strings.Contains(err.Error(), "'record' không đúng định dạng") || strings.Contains(err.Error(), "zz") {
			t.Errorf("%s: %v", name, err)
		}
		if st.tx.puts+st.tx.privPuts+st.tx.setEvents != 0 {
			t.Errorf("%s: không được ghi", name)
		}
	}
}

func TestH09ConfFormat(t *testing.T) {
	for conf, ok := range map[string]bool{
		"0": true, "1": true, "0.5": true, "0.1234": true, "1.0": true, "1.0000": true, "0.0000": true,
		"": false, "1.0001": false, "1.00000": false, "0.12345": false, ".5": false, "0.": false, "00.5": false,
		"+0.5": false, "-0.0000": false, "5e-1": false, "0x1p-1": false, " 0.5": false, "0.5\n": false,
	} {
		st, c, officer := b01Ledger()
		b := baseBallot()
		b.conf = conf
		err := b.send(st, c, officer)
		if ok && err != nil {
			t.Errorf("%q phải được nhận: %v", conf, err)
		}
		if !ok && (err == nil || err.Error() != "conf phải là số trong [0,1], tối đa 4 chữ số thập phân") {
			t.Errorf("%q: %v", conf, err)
		}
	}
}

func TestH09ReadArgumentsCheckedFirst(t *testing.T) {
	st, c, officer := b01Ledger()
	b := baseBallot()
	must(t, b.send(st, c, officer))
	const arg = "zz-chưa-kiểm"
	for name, tc := range map[string]struct {
		call func() error
		want string
	}{
		"GetBallotCommit": {func() error { _, err := c.GetBallotCommit(officer, arg); return err }, "commit phải là hex"},
		"VerifyBallot":    {func() error { _, err := c.VerifyBallot(officer, arg); return err }, "pseudoID phải là hex"},
		"VerifyBatch":     {func() error { _, err := c.VerifyBatch(officer, arg); return err }, "batchID không đúng dạng"},
		"VerifyBallot/không có quyền": {func() error { _, err := c.VerifyBallot(ctxAs(st, mspCommission, ""), arg); return err },
			"không được phép xác minh phiếu"},
	} {
		st.tx = txBuffer{}
		err := tc.call()
		if err == nil || !strings.Contains(err.Error(), tc.want) || strings.Contains(err.Error(), "zz-") {
			t.Errorf("%s: %v", name, err)
		}
		if len(st.tx.reads)+st.tx.privGets != 0 {
			t.Errorf("%s: đã đọc sổ cái", name)
		}
	}
	got, err := c.GetBallotCommit(officer, b.commitment())
	if err != nil || got.Commit != b.commitment() {
		t.Errorf("đối chứng: %v, %v", got, err)
	}
}

func TestH09VerifyBallotPseudonymMustMatchRecord(t *testing.T) {
	st, c, officer := b01Ledger()
	b := baseBallot()
	must(t, b.send(st, c, officer))
	if ok, err := c.VerifyBallot(officer, b.pseudoID); err != nil || !ok {
		t.Fatalf("đối chứng: %v, %v", ok, err)
	}
	// Commit tính từ đối số vẫn khớp; chỉ pseudoId trong bản ghi private khác.
	key := "ballotpriv:" + b.pseudoID
	st.private[key] = []byte(strings.Replace(string(st.private[key]), b.pseudoID, strings.Repeat("ef", pseudoIDSize), 1))
	if ok, err := c.VerifyBallot(officer, b.pseudoID); err != nil || ok {
		t.Errorf("pseudoID khác bản ghi: %v, %v", ok, err)
	}
}

func TestH09VerifyBatchStatusAndContiguity(t *testing.T) {
	for status, want := range map[string]bool{
		setLocked: true, setClosed: true, setProposed: false, setRejected: false, setSuperseded: false, "": false,
	} {
		st, c, officer, r := b02Locked(t, 3)
		legacyBatch(t, st, bid("L"), sid("S"), r)
		set := storedSet(st, sid("S"))
		set.Status = status
		putState(t, st, "expectedset:"+sid("S"), set)
		if ok, err := c.VerifyBatch(officer, bid("L")); err != nil || ok != want {
			t.Errorf("trạng thái %q: %v, %v", status, ok, err)
		}
	}
	for name, tc := range map[string]struct {
		pick []int
		want bool
	}{"đoạn giữa": {[]int{1, 2}, true}, "cách quãng": {[]int{0, 2}, false}, "hai đầu": {[]int{0, 3}, false}} {
		st, c, officer, r := b02Locked(t, 4)
		legacyBatch(t, st, bid("L"), sid("S"), []string{r[tc.pick[0]], r[tc.pick[1]]})
		if ok, err := c.VerifyBatch(officer, bid("L")); err != nil || ok != tc.want {
			t.Errorf("%s: %v, %v", name, ok, err)
		}
	}
}

// Vai trò cho RecordModelAnchor còn mở (Q3.5, D-13.4): chỉ giới hạn theo MSP.
func TestH09ModelAnchorIsLimitedByMSPOnly(t *testing.T) {
	for i, who := range everyIdentity() {
		st, c, _ := b01Ledger()
		err := c.RecordModelAnchor(ctxAs(st, who.msp, who.role), imageOf("m"+strconv.Itoa(i)), imageOf("n"))
		if (err == nil) != (who.msp == mspCommission) {
			t.Errorf("%s: %v", who.id, err)
		}
	}
}
