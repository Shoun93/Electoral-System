package b03prep

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"slices"
	"strings"
	"time"
)

// HistoryEntry: một mục lịch sử của một khóa, như peer trả về.
type HistoryEntry struct {
	TxID            string
	ClientTimestamp time.Time // giờ do client khai, KHÔNG phải bằng chứng thời gian
	IsDelete        bool
	Value           []byte
}

// AuditEntry: đúng các trường được trả ra; không có value, refs, lý do hay định danh.
type AuditEntry struct {
	TxID            string `json:"txId"`
	ClientTimestamp string `json:"clientTimestamp"`
	IsDelete        bool   `json:"isDelete"`
	RecordStatus    string `json:"recordStatus"`
	ValueSHA256     string `json:"valueSha256"`
}

// History: Truncated cho biết còn mục bị bỏ vì quá giới hạn.
type History struct {
	Entries   []AuditEntry `json:"entries"`
	Truncated bool         `json:"truncated"`
}

var auditStatuses = []string{SetProposed, SetLocked, SetRejected, SetClosed, SetSuperseded, ProposalApproved}

// recordStatus: chỉ trả giá trị trong danh sách đóng, để chuỗi lạ trong value không lọt ra. Bản ghi lô
// (có batchId) luôn rỗng. Đọc bằng map vì giải mã vào struct không phân biệt hoa thường của tên trường.
func recordStatus(value []byte) string {
	var fields map[string]json.RawMessage
	var status string
	if json.Unmarshal(value, &fields) != nil || fields["batchId"] != nil ||
		json.Unmarshal(fields["status"], &status) != nil || !slices.Contains(auditStatuses, status) {
		return ""
	}
	return status
}

// RedactHistory giữ thứ tự của peer và lấy tối đa limit mục đầu.
func RedactHistory(entries []HistoryEntry, limit int) (History, error) {
	if limit <= 0 {
		return History{}, errors.New("limit phải dương")
	}
	h := History{Entries: []AuditEntry{}, Truncated: len(entries) > limit}
	for _, e := range entries[:min(limit, len(entries))] {
		a := AuditEntry{TxID: e.TxID, ClientTimestamp: e.ClientTimestamp.UTC().Format(time.RFC3339Nano), IsDelete: e.IsDelete}
		if !e.IsDelete {
			sum := sha256.Sum256(e.Value)
			a.RecordStatus, a.ValueSHA256 = recordStatus(e.Value), hex.EncodeToString(sum[:])
		}
		h.Entries = append(h.Entries, a)
	}
	return h, nil
}

// AllowedAuditKey: chỉ bản ghi tập, lô và đề xuất, với ID đúng dạng mờ.
func AllowedAuditKey(key string) bool {
	prefix, id, ok := strings.Cut(key, ":")
	if !ok {
		return false
	}
	switch prefix {
	case "expectedset":
		return setIDPattern.MatchString(id)
	case "batch":
		return batchIDPattern.MatchString(id)
	case "proposal":
		return proposalIDPattern.MatchString(id)
	}
	return false
}
