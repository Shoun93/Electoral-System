package main

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"strings"
	"testing"

	"github.com/hyperledger/fabric-chaincode-go/v2/pkg/cid"
	"github.com/hyperledger/fabric-chaincode-go/v2/shim"
	"github.com/hyperledger/fabric-contract-api-go/v2/contractapi"
)

// txState là trạng thái sổ cái dùng chung giữa nhiều fakeStub (nhiều danh tính) trong một test,
// để mô phỏng nhiều giao dịch nối tiếp của các vai trò khác nhau trên cùng một "mạng".
type txState struct {
	state, private map[string][]byte
	transient      map[string][]byte
}

type fakeStub struct {
	shim.ChaincodeStubInterface
	st *txState
}

func (s fakeStub) GetState(k string) ([]byte, error)          { return s.st.state[k], nil }
func (s fakeStub) PutState(k string, v []byte) error          { s.st.state[k] = v; return nil }
func (s fakeStub) PutPrivateData(_, k string, v []byte) error { s.st.private[k] = v; return nil }
func (s fakeStub) GetPrivateData(_, k string) ([]byte, error) { return s.st.private[k], nil }
func (s fakeStub) GetTransient() (map[string][]byte, error)   { return s.st.transient, nil }

type fakeID struct {
	cid.ClientIdentity
	msp, role string
}

func (f fakeID) GetMSPID() (string, error) { return f.msp, nil }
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
	ctx := &contractapi.TransactionContext{}
	ctx.SetStub(fakeStub{st: st})
	ctx.SetClientIdentity(fakeID{msp: msp, role: role})
	return ctx
}

var testSalt = strings.Repeat("k", saltSize)

func recordJSON(pred, conf, imageSHA string) []byte {
	b, _ := json.Marshal(map[string]string{"pred": pred, "conf": conf, "imageSha256": imageSHA})
	return b
}

var testImageSHA = strings.Repeat("cd", 32) // 64 ký tự hex giả lập
var testPseudoID = strings.Repeat("ab", 16) // 32 ký tự hex (16 byte)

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
	c := &BallotChaincode{}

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
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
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

func TestRecordBallotDuplicatePseudoIDRejected(t *testing.T) {
	st := newLedger()
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	c := &BallotChaincode{}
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

func setupLockedSet(t *testing.T, st *txState, c *BallotChaincode, setID string, n int) []string {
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
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	commit := computeCommit([]byte(testSalt), testPseudoID, "valid", 0.9000, testImageSHA)
	refsJSON, _ := json.Marshal([]string{commit, commit})
	if err := c.RegisterExpectedBallots(officer, "set-dup", string(refsJSON)); err == nil {
		t.Fatal("ref trùng trong cùng lần đăng ký phải bị từ chối")
	}
}

func TestLockExpectedSetRejectsWrongRole(t *testing.T) {
	st := newLedger()
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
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
	c := &BallotChaincode{}
	b, _ := json.Marshal(ExpectedSetRecord{SetID: "set-bad", Status: setLocked, Attested: false})
	st.state["expectedset:set-bad"] = b
	officer := ctxAs(st, mspCountingBoard, roleCountingOfficer)
	if err := c.CommitBatch(officer, "batch-bad", "set-bad"); err == nil {
		t.Fatal("set rỗng chưa Attested phải bị từ chối")
	}
}

func TestRecordModelAnchorUnchanged(t *testing.T) {
	st := newLedger()
	c := &BallotChaincode{}
	commission := ctxAs(st, mspCommission, "")
	sha := strings.Repeat("ab", 32)
	if err := c.RecordModelAnchor(commission, sha, sha); err != nil {
		t.Fatal(err)
	}
	if err := c.RecordModelAnchor(commission, sha, sha); err == nil {
		t.Fatal("ghi đè model anchor phải bị từ chối")
	}
}
