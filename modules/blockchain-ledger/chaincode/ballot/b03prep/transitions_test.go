package b03prep

import (
	"crypto/sha256"
	"encoding/hex"
	"reflect"
	"strings"
	"testing"
)

func h(s string) string { x := sha256.Sum256([]byte(s)); return hex.EncodeToString(x[:]) }

var (
	setA, setB, setC = "set_" + h("A")[:32], "set_" + h("B")[:32], "set_" + h("C")[:32]
	propID           = "prop_" + h("p")[:32]
	// ref tăng dần
	r1, r2, r3 = strings.Repeat("1", 64), strings.Repeat("2", 64), strings.Repeat("3", 64)
	proposer   = Actor{h("proposer"), "person_" + h("x")[:32]}
	approver   = Actor{h("approver"), "person_" + h("y")[:32]}
	rules      = Rules{ReasonCodes: []string{"CODE_A"}, CAUniquePersonID: true, MaxSetRefs: 2}
)

// fixture: yêu cầu hợp lệ và trạng thái thỏa mọi điều kiện của loại đó.
func fixture(kind Kind) (Request, State) {
	req := Request{ID: propID, Kind: kind, SetID: setA}
	st := State{Set: &Set{setA, []string{r1, r2}, 2, h("root"), SetLocked, h("recorder")}}
	switch kind {
	case Close:
		st.RefBatch = map[string]string{r1: "b", r2: "b"}
	case Empty:
		st.Set = nil
	case Supersede:
		req.NewSetID, req.Refs, req.ReasonCode = setB, []string{r2, r3}, "CODE_A"
		st.RefOwner = map[string]string{r1: setA, r2: setA}
		st.Recorded = map[string]bool{r2: true, r3: true}
	}
	return req, st
}

func TestProposeAndApprove(t *testing.T) {
	for _, tc := range []struct {
		kind Kind
		want Effect
	}{
		{Close, Effect{SetID: setA, SetStatus: SetClosed, OwnerRefs: []string{}, ReleasedRefs: []string{}}},
		{Empty, Effect{SetID: setA, SetStatus: SetClosed, OwnerRefs: []string{}, ReleasedRefs: []string{}}},
		{Supersede, Effect{SetID: setA, SetStatus: SetSuperseded, NewSetID: setB, NewSetStatus: SetProposed,
			OwnerRefs: []string{r2, r3}, ReleasedRefs: []string{r1}}},
	} {
		req, st := fixture(tc.kind)
		p, err := Propose(req, proposer, st, rules)
		if err != nil || p.Status != ProposalProposed || p.Proposer != proposer || p.Approver != (Actor{}) ||
			!reflect.DeepEqual(p.ReleasedRefs, tc.want.ReleasedRefs) {
			t.Fatalf("%s Propose: %+v, %v", tc.kind, p, err)
		}
		done, e, err := Approve(p, p.PayloadHash, approver, st, rules)
		if err != nil || done.Status != ProposalApproved || done.Approver != approver || !reflect.DeepEqual(e, tc.want) {
			t.Fatalf("%s Approve: %+v, %+v, %v", tc.kind, done, e, err)
		}
		// ReleasedRefs của đề xuất không được tin: Approve tính lại.
		forged := p
		forged.ReleasedRefs = []string{r3}
		fp, fe, err := Approve(forged, p.PayloadHash, approver, st, rules)
		if err != nil || !reflect.DeepEqual(fe, tc.want) || !reflect.DeepEqual(fp.ReleasedRefs, tc.want.ReleasedRefs) {
			t.Fatalf("%s ReleasedRefs giả: %+v, %v", tc.kind, fe, err)
		}
		// Một đề xuất chỉ được quyết định một lần.
		no, err := Reject(p)
		if err != nil || no.Status != ProposalRejected || no.Approver != (Actor{}) {
			t.Fatalf("%s Reject: %+v, %v", tc.kind, no, err)
		}
		for _, decided := range []Proposal{done, no} {
			if _, _, err := Approve(decided, decided.PayloadHash, approver, st, rules); err == nil {
				t.Errorf("%s: phê duyệt đề xuất đã %s", tc.kind, decided.Status)
			}
			if _, err := Reject(decided); err == nil {
				t.Errorf("%s: từ chối đề xuất đã %s", tc.kind, decided.Status)
			}
		}
	}
}

// Mỗi điều kiện bị phá phải làm cả Propose lẫn Approve từ chối; đối chứng là fixture chưa sửa.
func TestConditionsAtProposalAndAgainAtApproval(t *testing.T) {
	for _, tc := range []struct {
		name string
		kind Kind
		edit func(*Request, *State, *Rules)
	}{
		{"CLOSE không có tập", Close, func(_ *Request, s *State, _ *Rules) { s.Set = nil }},
		{"CLOSE bản ghi của tập khác", Close, func(_ *Request, s *State, _ *Rules) { s.Set.SetID = setC }},
		{"CLOSE tập không có ref", Close, func(_ *Request, s *State, _ *Rules) { s.Set.Refs = nil }},
		{"CLOSE còn ref chưa vào lô", Close, func(_ *Request, s *State, _ *Rules) { delete(s.RefBatch, r2) }},
		{"CLOSE kèm tập mới", Close, func(q *Request, _ *State, _ *Rules) { q.NewSetID = setB }},
		{"CLOSE kèm refs", Close, func(q *Request, _ *State, _ *Rules) { q.Refs = []string{r1} }},
		{"CLOSE kèm mã lý do", Close, func(q *Request, _ *State, _ *Rules) { q.ReasonCode = "CODE_A" }},
		{"EMPTY tập đã có", Empty, func(_ *Request, s *State, _ *Rules) { s.Set = &Set{SetID: setA, Status: SetRejected} }},
		{"EMPTY kèm refs", Empty, func(q *Request, _ *State, _ *Rules) { q.Refs = []string{r1} }},
		{"SUPERSEDE không có tập cũ", Supersede, func(_ *Request, s *State, _ *Rules) { s.Set = nil }},
		{"SUPERSEDE tập cũ đã có lô", Supersede, func(_ *Request, s *State, _ *Rules) { s.RefBatch = map[string]string{r1: "b"} }},
		{"SUPERSEDE tập mới đã có", Supersede, func(_ *Request, s *State, _ *Rules) { s.NewSet = &Set{SetID: setB} }},
		{"SUPERSEDE tập mới trùng tập cũ", Supersede, func(q *Request, _ *State, _ *Rules) { q.NewSetID = setA }},
		{"SUPERSEDE tập mới sai dạng", Supersede, func(q *Request, _ *State, _ *Rules) { q.NewSetID = "set_x" }},
		{"SUPERSEDE ref chưa ghi", Supersede, func(_ *Request, s *State, _ *Rules) { delete(s.Recorded, r3) }},
		{"SUPERSEDE ref của tập thứ ba", Supersede, func(_ *Request, s *State, _ *Rules) { s.RefOwner[r3] = setC }},
		{"SUPERSEDE chủ ref rỗng", Supersede, func(_ *Request, s *State, _ *Rules) { s.RefOwner[r3] = "" }},
		{"SUPERSEDE thiếu mã lý do", Supersede, func(q *Request, _ *State, _ *Rules) { q.ReasonCode = "" }},
		{"SUPERSEDE mã lạ", Supersede, func(q *Request, _ *State, _ *Rules) { q.ReasonCode = "CODE_B" }},
		{"SUPERSEDE chưa có danh sách mã", Supersede, func(_ *Request, _ *State, u *Rules) { u.ReasonCodes = nil }},
		{"SUPERSEDE mã rỗng nằm trong danh sách", Supersede, func(q *Request, _ *State, u *Rules) { q.ReasonCode, u.ReasonCodes = "", []string{""} }},
		{"SUPERSEDE không có ref", Supersede, func(q *Request, _ *State, _ *Rules) { q.Refs = nil }},
		{"SUPERSEDE quá giới hạn", Supersede, func(_ *Request, _ *State, u *Rules) { u.MaxSetRefs = 1 }},
		{"SUPERSEDE chưa đặt giới hạn", Supersede, func(_ *Request, _ *State, u *Rules) { u.MaxSetRefs = 0 }},
		{"SUPERSEDE refs sai thứ tự", Supersede, func(q *Request, _ *State, _ *Rules) { q.Refs = []string{r3, r2} }},
		{"SUPERSEDE ref sai dạng", Supersede, func(q *Request, s *State, _ *Rules) { q.Refs, s.Recorded["zz"] = []string{r2, "zz"}, true }},
		{"ID đề xuất sai dạng", Close, func(q *Request, _ *State, _ *Rules) { q.ID = "p1" }},
		{"setID sai dạng", Empty, func(q *Request, _ *State, _ *Rules) { q.SetID = "set_1" }},
		{"loại lạ", Close, func(q *Request, _ *State, _ *Rules) { q.Kind = "REOPEN" }},
	} {
		req, st := fixture(tc.kind)
		p, err := Propose(req, proposer, st, rules)
		if err != nil {
			t.Fatalf("%s đối chứng: %v", tc.name, err)
		}
		u := rules
		tc.edit(&req, &st, &u)
		if _, err := Propose(req, proposer, st, u); err == nil {
			t.Errorf("%s: Propose phải từ chối", tc.name)
		}
		p.Request = req
		// Tính lại hash cho đúng yêu cầu đã sửa, để chỉ điều kiện mới làm Approve từ chối.
		p.PayloadHash, err = payloadHash(req, st.Set)
		if err != nil {
			t.Fatal(err)
		}
		if _, _, err := Approve(p, p.PayloadHash, approver, st, u); err == nil {
			t.Errorf("%s: Approve phải từ chối", tc.name)
		}
	}
}

func TestOnlyLockedSetsMove(t *testing.T) {
	for _, status := range []string{SetProposed, SetLocked, SetRejected, SetClosed, SetSuperseded, "", "OPEN"} {
		for _, kind := range []Kind{Close, Empty, Supersede} {
			req, st := fixture(kind)
			if kind == Empty {
				st.Set = &Set{SetID: setA}
			}
			st.Set.Status = status
			_, err := Propose(req, proposer, st, rules)
			if want := status == SetLocked && kind != Empty; (err == nil) != want {
				t.Errorf("%s trên tập %q: %v", kind, status, err)
			}
		}
	}
}

func TestPayloadHash(t *testing.T) {
	req, st := fixture(Supersede)
	got, err := payloadHash(req, st.Set)
	want := h(`{"kind":"SUPERSEDE","id":"` + propID + `","setId":"` + setA + `","newSetId":"` + setB +
		`","refs":["` + r2 + `","` + r3 + `"],"reasonCode":"CODE_A","count":2,"root":"` + h("root") + `"}`)
	if err != nil || got != want {
		t.Errorf("JSON chính tắc: %s, %v", got, err)
	}
	req, _ = fixture(Empty)
	got, err = payloadHash(req, nil)
	if err != nil || got != h(`{"kind":"EMPTY","id":"`+propID+`","setId":"`+setA+`","newSetId":"","refs":[],"reasonCode":"","count":0,"root":""}`) {
		t.Errorf("EMPTY: %s, %v", got, err)
	}
}

// Phê duyệt gắn với đúng nội dung: hash người phê duyệt đưa vào, hash đã lưu và tập hiện tại phải khớp.
func TestApprovalBoundToContent(t *testing.T) {
	for _, tc := range []struct {
		name string
		edit func(*Proposal, *State, *string)
	}{
		{"hash người duyệt khác", func(_ *Proposal, _ *State, x *string) { *x = h("other") }},
		{"hash rỗng", func(p *Proposal, _ *State, x *string) { *x = "" }},
		{"root của tập đã đổi", func(_ *Proposal, s *State, _ *string) { s.Set.Root = h("new") }},
		{"count của tập đã đổi", func(_ *Proposal, s *State, _ *string) { s.Set.Count = 3 }},
		{"đề xuất đã lưu bị sửa refs", func(p *Proposal, s *State, _ *string) { p.Refs = []string{r3} }},
		{"hash đã lưu bị sửa", func(p *Proposal, _ *State, _ *string) { p.PayloadHash = h("other") }},
	} {
		req, st := fixture(Supersede)
		p, err := Propose(req, proposer, st, rules)
		if err != nil {
			t.Fatal(err)
		}
		hash := p.PayloadHash
		if _, _, err := Approve(p, hash, approver, st, rules); err != nil {
			t.Fatalf("%s đối chứng: %v", tc.name, err)
		}
		tc.edit(&p, &st, &hash)
		if _, _, err := Approve(p, hash, approver, st, rules); err == nil {
			t.Errorf("%s: phải từ chối", tc.name)
		}
	}
}

func TestTwoPeople(t *testing.T) {
	for _, tc := range []struct {
		name string
		edit func(a, b *Actor, s *State, u *Rules)
	}{
		{"thiếu personId người đề xuất", func(a, _ *Actor, _ *State, _ *Rules) { a.PersonID = "" }},
		{"thiếu personId người duyệt", func(_, b *Actor, _ *State, _ *Rules) { b.PersonID = "" }},
		{"personId không mờ", func(_, b *Actor, _ *State, _ *Rules) { b.PersonID = "nguyen.van.a" }},
		{"personId người đề xuất không mờ", func(a, _ *Actor, _ *State, _ *Rules) { a.PersonID = "0123456789" }},
		{"cùng personId", func(a, b *Actor, _ *State, _ *Rules) { b.PersonID = a.PersonID }},
		{"cùng định danh", func(a, b *Actor, _ *State, _ *Rules) { b.IdentityHash = a.IdentityHash }},
		{"thiếu mã băm người đề xuất", func(a, _ *Actor, _ *State, _ *Rules) { a.IdentityHash = "" }},
		{"thiếu mã băm người duyệt", func(_, b *Actor, _ *State, _ *Rules) { b.IdentityHash = "" }},
		{"người duyệt là người ghi tập", func(_, b *Actor, s *State, _ *Rules) { b.IdentityHash = s.Set.RecorderHash }},
		{"tập không có recorderHash", func(_, _ *Actor, s *State, _ *Rules) { s.Set.RecorderHash = "" }},
		{"CA chưa bảo đảm personId", func(_, _ *Actor, _ *State, u *Rules) { u.CAUniquePersonID = false }},
	} {
		req, st := fixture(Close)
		good, err := Propose(req, proposer, st, rules)
		if err != nil {
			t.Fatal(err)
		}
		if _, _, err := Approve(good, good.PayloadHash, approver, st, rules); err != nil {
			t.Fatalf("%s đối chứng: %v", tc.name, err)
		}
		a, b, u := proposer, approver, rules
		tc.edit(&a, &b, &st, &u)
		if a != proposer {
			if _, err := Propose(req, a, st, u); (err == nil) != (checkActor(a) == nil) {
				t.Errorf("%s: Propose %v", tc.name, err)
			}
		}
		p := good
		p.Proposer = a
		if _, _, err := Approve(p, p.PayloadHash, b, st, u); err == nil {
			t.Errorf("%s: Approve phải từ chối", tc.name)
		}
	}
	for _, a := range []Actor{{h("a"), ""}, {"", proposer.PersonID}, {h("a"), "x"}} {
		req, st := fixture(Close)
		if _, err := Propose(req, a, st, rules); err == nil {
			t.Errorf("Propose nhận %+v", a)
		}
	}
}

func TestErrorsDoNotRepeatInput(t *testing.T) {
	const mark = "SECRET-ward7-blank"
	bad := Actor{mark, mark}
	for _, kind := range []Kind{Close, Empty, Supersede, mark} {
		for _, edit := range []func(*Request, *State){
			func(q *Request, _ *State) { q.ID = mark },
			func(q *Request, _ *State) { q.SetID = mark },
			func(q *Request, _ *State) { q.NewSetID = mark },
			func(q *Request, _ *State) { q.Refs = []string{mark} },
			func(q *Request, _ *State) { q.ReasonCode = mark },
			func(_ *Request, s *State) { s.Set = &Set{SetID: mark, Status: mark, Root: mark} },
		} {
			req, st := fixture(kind)
			edit(&req, &st)
			_, err1 := Propose(req, proposer, st, rules)
			_, err2 := Propose(req, bad, st, rules)
			_, _, err3 := Approve(Proposal{Request: req, Status: ProposalProposed, Proposer: proposer}, mark, approver, st, rules)
			_, _, err4 := Approve(Proposal{Request: req, Status: mark, Proposer: bad}, mark, bad, st, rules)
			_, err5 := Reject(Proposal{Request: req, Status: mark})
			// Mã băm đúng để tới được lỗi personId.
			_, err6 := Propose(req, Actor{h("a"), mark}, st, rules)
			for _, err := range []error{err1, err2, err3, err4, err5, err6} {
				if err != nil && strings.Contains(err.Error(), mark) {
					t.Errorf("lỗi lặp lại dữ liệu: %v", err)
				}
			}
		}
	}
}
