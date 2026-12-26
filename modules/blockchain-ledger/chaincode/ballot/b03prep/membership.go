// Package b03prep: hàm thuần chuẩn bị cho B03 và B04. main.go KHÔNG import gói này: không hàm nào ở đây
// đang chạy trên sổ cái. Gói không đọc ledger, không kiểm MSP/role; người gọi phải tự đọc mọi khóa mà một
// quy tắc phụ thuộc, vì khóa không được đưa vào được hiểu là không tồn tại.
package b03prep

import "slices"

// Batch: phần của một bản ghi lô cần cho việc kiểm quan hệ tập và lô.
type Batch struct {
	BatchID string
	SetID   string
	Refs    []string
}

// StrayBatches (Q3.22) trả về ID, tăng dần, của mọi bản ghi lô liên quan tới tập mà refbatch không đỡ trọn:
// lô không có ref, khai tập khác, có ref ngoài tập, hoặc có ref mà refbatch trỏ tới lô khác hay không trỏ đâu.
// batches phải là MỌI bản ghi lô cần xét; chaincode hiện không liệt kê được chúng (cần PM duyệt, D-14).
// Không kiểm count, root, thứ tự refs hay ref chưa vào lô nào: đó là việc của VerifyBatch và ListUnbatchedRefs.
func StrayBatches(setID string, setRefs []string, batches []Batch, refBatch map[string]string) []string {
	stray := []string{}
	for _, b := range batches {
		touches, bad := b.SetID == setID, len(b.Refs) == 0 || b.SetID != setID
		for _, r := range b.Refs {
			inSet := slices.Contains(setRefs, r)
			owner, ok := refBatch[r]
			touches = touches || inSet
			bad = bad || !inSet || !ok || owner != b.BatchID
		}
		if touches && bad {
			stray = append(stray, b.BatchID)
		}
	}
	slices.Sort(stray)
	return slices.Compact(stray)
}
