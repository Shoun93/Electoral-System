package b03prep

import (
	"encoding/json"
	"reflect"
	"strings"
	"testing"
	"time"
)

func TestRedactHistory(t *testing.T) {
	at := time.Date(2026, 1, 2, 10, 4, 5, 6, time.FixedZone("x", 7*3600))
	const stamp = "2026-01-02T03:04:05.000000006Z"
	for _, tc := range []struct {
		name, value, status string
		del                 bool
	}{
		{"tập", `{"status":"LOCKED","refs":["SECRET"],"recorderHash":"SECRET"}`, "LOCKED", false},
		{"đề xuất", `{"status":"APPROVED","reasonCode":"SECRET","proposer":"SECRET"}`, "APPROVED", false},
		{"từ chối", `{"status":"REJECTED"}`, "REJECTED", false},
		{"đóng", `{"status":"CLOSED"}`, "CLOSED", false},
		{"thay thế", `{"status":"SUPERSEDED"}`, "SUPERSEDED", false},
		{"chờ", `{"status":"PROPOSED"}`, "PROPOSED", false},
		{"lô luôn rỗng", `{"batchId":"b","status":"LOCKED"}`, "", false},
		{"trạng thái lạ", `{"status":"SECRET"}`, "", false},
		{"tên trường khác hoa thường", `{"Status":"LOCKED"}`, "", false},
		{"status không phải chuỗi", `{"status":7}`, "", false},
		{"không phải object", `"LOCKED"`, "", false},
		{"không phải JSON", `SECRET`, "", false},
		{"xóa", `{"status":"LOCKED","x":"SECRET"}`, "", true},
	} {
		got, err := RedactHistory([]HistoryEntry{{"tx1", at, tc.del, []byte(tc.value)}}, 1)
		want := AuditEntry{TxID: "tx1", ClientTimestamp: stamp, IsDelete: tc.del, RecordStatus: tc.status}
		if !tc.del {
			want.ValueSHA256 = h(tc.value)
		}
		if err != nil || !reflect.DeepEqual(got, History{Entries: []AuditEntry{want}}) {
			t.Errorf("%s: %+v, %v", tc.name, got, err)
		}
		if b, _ := json.Marshal(got); strings.Contains(string(b), "SECRET") {
			t.Errorf("%s: lộ dữ liệu: %s", tc.name, b)
		}
	}
	// Đúng tên trường, không thêm không bớt.
	got, _ := RedactHistory([]HistoryEntry{{TxID: "t", ClientTimestamp: at, IsDelete: true}}, 1)
	b, _ := json.Marshal(got)
	if want := `{"entries":[{"txId":"t","clientTimestamp":"` + stamp + `","isDelete":true,"recordStatus":"","valueSha256":""}],"truncated":false}`; string(b) != want {
		t.Errorf("JSON: %s", b)
	}
}

func TestRedactHistoryLimit(t *testing.T) {
	in := []HistoryEntry{{TxID: "c"}, {TxID: "a"}, {TxID: "b"}}
	for _, tc := range []struct {
		limit     int
		ids       string
		truncated bool
	}{{1, "c", true}, {2, "ca", true}, {3, "cab", false}, {4, "cab", false}} {
		got, err := RedactHistory(in, tc.limit)
		ids := ""
		for _, e := range got.Entries {
			ids += e.TxID
		}
		if err != nil || ids != tc.ids || got.Truncated != tc.truncated {
			t.Errorf("limit %d: %q %v %v", tc.limit, ids, got.Truncated, err)
		}
	}
	for _, limit := range []int{0, -1} {
		if _, err := RedactHistory(in, limit); err == nil {
			t.Errorf("limit %d: %v", limit, err)
		}
	}
	got, err := RedactHistory(nil, 5)
	if b, _ := json.Marshal(got); err != nil || string(b) != `{"entries":[],"truncated":false}` {
		t.Errorf("khóa không có: %s, %v", b, err)
	}
}

func TestAllowedAuditKey(t *testing.T) {
	id := h("k")[:32]
	for key, want := range map[string]bool{
		"expectedset:set_" + id: true, "batch:batch_" + id: true, "proposal:prop_" + id: true,
		"ballotcommit:" + h("k"): false, "refowner:" + h("k"): false, "refbatch:" + h("k"): false,
		"model:" + h("k"): false, "expectedset:batch_" + id: false, "batch:set_" + id: false,
		"proposal:p1": false, "expectedset:set_" + strings.ToUpper(id): false, "expectedset:set_" + id + "0": false,
		"set_" + id: false, "expectedset": false, "": false, "batch:batch_" + id + ":x": false,
	} {
		if got := AllowedAuditKey(key); got != want {
			t.Errorf("%q = %v", key, got)
		}
	}
}

// Bản ghi đề xuất được mã hóa JSON phải cho RedactHistory đọc được trạng thái.
func TestRedactHistoryReadsProposalStatus(t *testing.T) {
	b, err := json.Marshal(Proposal{Status: ProposalApproved})
	if err != nil {
		t.Fatal(err)
	}
	got, err := RedactHistory([]HistoryEntry{{Value: b}}, 1)
	if err != nil || got.Entries[0].RecordStatus != ProposalApproved {
		t.Errorf("%+v, %v", got, err)
	}
}
