package b03prep

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"regexp"
	"slices"
)

// Trạng thái của tập và của đề xuất; không có trạng thái nào khác.
const (
	SetProposed   = "PROPOSED"
	SetLocked     = "LOCKED"
	SetRejected   = "REJECTED"
	SetClosed     = "CLOSED"
	SetSuperseded = "SUPERSEDED"

	ProposalProposed = "PROPOSED"
	ProposalApproved = "APPROVED"
	ProposalRejected = "REJECTED"
)

type Kind string

const (
	Close     Kind = "CLOSE"
	Empty     Kind = "EMPTY"
	Supersede Kind = "SUPERSEDE"
)

var (
	setIDPattern      = regexp.MustCompile(`^set_[0-9a-f]{32}$`)
	batchIDPattern    = regexp.MustCompile(`^batch_[0-9a-f]{32}$`)
	proposalIDPattern = regexp.MustCompile(`^prop_[0-9a-f]{32}$`)
	// Dạng mờ của personId là giả định theo các ID khác; CA chưa xác nhận (D-13.1).
	personIDPattern = regexp.MustCompile(`^person_[0-9a-f]{32}$`)
	sha256Pattern   = regexp.MustCompile(`^[0-9a-f]{64}$`)
)

// Actor: người đề xuất hoặc phê duyệt.
type Actor struct {
	IdentityHash string `json:"identityHash"`
	PersonID     string `json:"personId"`
}

// Set: phần của bản ghi expectedset mà các điều kiện cần.
type Set struct {
	SetID        string
	Refs         []string
	Count        int
	Root         string
	Status       string
	RecorderHash string
}

// State: những gì người gọi đã đọc từ ledger cho một đề xuất.
type State struct {
	Set      *Set              // tập SetID; nil = không có bản ghi
	NewSet   *Set              // SUPERSEDE: bản ghi của NewSetID; nil = không có
	RefBatch map[string]string // refbatch:<ref>
	RefOwner map[string]string // refowner:<ref>
	Recorded map[string]bool   // có ballotcommit:<ref>
}

// Request: nội dung người đề xuất gửi. Refs và ReasonCode chỉ dành cho SUPERSEDE.
type Request struct {
	ID         string   `json:"id"`
	Kind       Kind     `json:"kind"`
	SetID      string   `json:"setId"`
	NewSetID   string   `json:"newSetId"`
	Refs       []string `json:"refs"`
	ReasonCode string   `json:"reasonCode"`
}

// Proposal: bản ghi đề xuất. Người gọi phải ghi nó một lần (putNew).
type Proposal struct {
	Request
	ReleasedRefs []string `json:"releasedRefs"`
	PayloadHash  string   `json:"payloadHash"`
	Proposer     Actor    `json:"proposer"`
	Approver     Actor    `json:"approver"`
	Status       string   `json:"status"`
}

// Rules: giá trị còn mở, không có mặc định; giá trị zero của một trường làm thao tác cần trường đó bị từ chối.
type Rules struct {
	ReasonCodes []string // danh sách mã lý do do PM duyệt (D-13.2)
	// CAUniquePersonID: CA cấp và bảo đảm personId duy nhất cho mỗi người (D-13.1). False thì không phê duyệt.
	CAUniquePersonID bool
	MaxSetRefs       int
}

// Effect: thay đổi mà một phê duyệt cho phép. Người gọi tự dựng bản ghi (kể cả Merkle root của tập mới).
type Effect struct {
	SetID, SetStatus       string   // EMPTY: tập được tạo mới với count 0, root rỗng, không có lô
	NewSetID, NewSetStatus string   // chỉ SUPERSEDE
	OwnerRefs              []string // refowner:<ref> ghi là NewSetID
	ReleasedRefs           []string // refowner:<ref> bị xóa
}

// checkActor: quy tắc bằng nhau trong mã KHÔNG chứng minh là hai người; một người giữ hai chứng thư có hai
// personId vẫn qua được. Chỉ CA cấp personId duy nhất mới bảo đảm điều đó (D-13.1).
func checkActor(a Actor) error {
	if !sha256Pattern.MatchString(a.IdentityHash) {
		return errors.New("thiếu hoặc sai mã băm định danh")
	}
	if !personIDPattern.MatchString(a.PersonID) {
		return errors.New("thiếu personId hoặc personId không đúng dạng")
	}
	return nil
}

func strictlyAscendingHashes(refs []string) bool {
	for i, r := range refs {
		if !sha256Pattern.MatchString(r) || (i > 0 && refs[i-1] >= r) {
			return false
		}
	}
	return true
}

// check: điều kiện của từng loại, dùng cho cả lúc đề xuất và lúc phê duyệt. Trả về các ref sẽ được giải phóng.
func check(req Request, st State, rules Rules) ([]string, error) {
	released := []string{}
	if !proposalIDPattern.MatchString(req.ID) {
		return nil, errors.New("ID đề xuất không đúng dạng")
	}
	if !setIDPattern.MatchString(req.SetID) {
		return nil, errors.New("setID không đúng dạng")
	}
	if req.Kind != Supersede && (req.NewSetID != "" || len(req.Refs) != 0 || req.ReasonCode != "") {
		return nil, errors.New("loại đề xuất này không nhận tập mới, refs hay mã lý do")
	}
	switch req.Kind {
	case Empty:
		if st.Set != nil {
			return nil, errors.New("EMPTY: tập đã tồn tại")
		}
		return released, nil
	case Close, Supersede:
	default:
		return nil, errors.New("loại đề xuất không được hỗ trợ")
	}
	old := st.Set
	if old == nil || old.SetID != req.SetID || old.Status != SetLocked || len(old.Refs) == 0 {
		return nil, errors.New("tập phải tồn tại và ở trạng thái LOCKED")
	}
	if req.Kind == Close {
		for _, r := range old.Refs {
			if _, ok := st.RefBatch[r]; !ok {
				return nil, errors.New("CLOSE: còn ref chưa vào lô")
			}
		}
		return released, nil
	}
	if !setIDPattern.MatchString(req.NewSetID) || req.NewSetID == req.SetID || st.NewSet != nil {
		return nil, errors.New("SUPERSEDE: tập mới phải đúng dạng, khác tập cũ và chưa tồn tại")
	}
	if req.ReasonCode == "" || !slices.Contains(rules.ReasonCodes, req.ReasonCode) {
		return nil, errors.New("SUPERSEDE: mã lý do không thuộc danh sách")
	}
	if len(req.Refs) == 0 || len(req.Refs) > rules.MaxSetRefs || !strictlyAscendingHashes(req.Refs) {
		return nil, errors.New("SUPERSEDE: refs phải là SHA-256 hex tăng dần, số lượng từ 1 đến giới hạn")
	}
	for _, r := range old.Refs {
		if _, ok := st.RefBatch[r]; ok {
			return nil, errors.New("SUPERSEDE: tập cũ đã có lô")
		}
		if !slices.Contains(req.Refs, r) {
			released = append(released, r)
		}
	}
	for _, r := range req.Refs {
		if !st.Recorded[r] {
			return nil, errors.New("SUPERSEDE: có ref chưa có ballotcommit")
		}
		if owner, ok := st.RefOwner[r]; ok && owner != req.SetID {
			return nil, errors.New("SUPERSEDE: có ref thuộc tập thứ ba")
		}
	}
	return released, nil
}

// payloadHash: SHA-256 của JSON chính tắc (thứ tự trường cố định, trường nào cũng có mặt), gắn phê duyệt
// với đúng nội dung đề xuất và count, root của tập hiện có (EMPTY: 0 và rỗng).
func payloadHash(req Request, set *Set) (string, error) {
	p := struct {
		Kind       Kind     `json:"kind"`
		ID         string   `json:"id"`
		SetID      string   `json:"setId"`
		NewSetID   string   `json:"newSetId"`
		Refs       []string `json:"refs"`
		ReasonCode string   `json:"reasonCode"`
		Count      int      `json:"count"`
		Root       string   `json:"root"`
	}{Kind: req.Kind, ID: req.ID, SetID: req.SetID, NewSetID: req.NewSetID,
		Refs: append([]string{}, req.Refs...), ReasonCode: req.ReasonCode}
	if set != nil {
		p.Count, p.Root = set.Count, set.Root
	}
	b, err := json.Marshal(p)
	if err != nil {
		return "", err
	}
	h := sha256.Sum256(b)
	return hex.EncodeToString(h[:]), nil
}

// Propose kiểm điều kiện và trả về đề xuất; không đổi gì trên tập.
func Propose(req Request, proposer Actor, st State, rules Rules) (Proposal, error) {
	if err := checkActor(proposer); err != nil {
		return Proposal{}, err
	}
	released, err := check(req, st, rules)
	if err != nil {
		return Proposal{}, err
	}
	hash, err := payloadHash(req, st.Set)
	if err != nil {
		return Proposal{}, err
	}
	req.Refs = append([]string{}, req.Refs...)
	return Proposal{Request: req, ReleasedRefs: released, PayloadHash: hash, Proposer: proposer, Status: ProposalProposed}, nil
}

// Approve kiểm lại mọi điều kiện trên trạng thái HIỆN TẠI. hash là giá trị người phê duyệt đã xem.
// p PHẢI là bản ghi đọc từ ledger theo ID, không bao giờ lấy từ client: payloadHash không gồm người đề xuất.
func Approve(p Proposal, hash string, approver Actor, st State, rules Rules) (Proposal, Effect, error) {
	fail := func(err error) (Proposal, Effect, error) { return Proposal{}, Effect{}, err }
	if p.Status != ProposalProposed {
		return fail(errors.New("đề xuất không ở trạng thái PROPOSED"))
	}
	if !rules.CAUniquePersonID {
		return fail(errors.New("chưa có personId duy nhất do CA bảo đảm (D-13.1)"))
	}
	for _, a := range []Actor{p.Proposer, approver} {
		if err := checkActor(a); err != nil {
			return fail(err)
		}
	}
	if approver.PersonID == p.Proposer.PersonID || approver.IdentityHash == p.Proposer.IdentityHash {
		return fail(errors.New("người phê duyệt phải khác người đề xuất"))
	}
	released, err := check(p.Request, st, rules)
	if err != nil {
		return fail(err)
	}
	// Bản ghi tập chưa có personId của người ghi tập, nên chỉ so được mã băm định danh.
	if st.Set != nil && (st.Set.RecorderHash == "" || approver.IdentityHash == st.Set.RecorderHash) {
		return fail(errors.New("người phê duyệt phải khác người ghi tập, và tập phải có recorderHash"))
	}
	now, err := payloadHash(p.Request, st.Set)
	if err != nil {
		return fail(err)
	}
	if hash != p.PayloadHash || hash != now {
		return fail(errors.New("payloadHash không khớp đề xuất hoặc tập hiện tại"))
	}
	p.Status, p.Approver, p.ReleasedRefs = ProposalApproved, approver, released
	e := Effect{SetID: p.SetID, SetStatus: SetClosed, OwnerRefs: []string{}, ReleasedRefs: released}
	if p.Kind == Supersede {
		e.SetStatus, e.NewSetID, e.NewSetStatus = SetSuperseded, p.NewSetID, SetProposed
		e.OwnerRefs = append(e.OwnerRefs, p.Refs...)
	}
	return p, e, nil
}

// Reject: chỉ đổi trạng thái đề xuất, không lưu định danh người từ chối và không đổi gì khác.
func Reject(p Proposal) (Proposal, error) {
	if p.Status != ProposalProposed {
		return Proposal{}, errors.New("đề xuất không ở trạng thái PROPOSED")
	}
	p.Status = ProposalRejected
	return p, nil
}
