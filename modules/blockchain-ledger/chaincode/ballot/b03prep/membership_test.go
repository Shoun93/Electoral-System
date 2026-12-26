package b03prep

import (
	"math/rand"
	"reflect"
	"slices"
	"sort"
	"testing"
)

func TestStrayBatches(t *testing.T) {
	set := []string{"a", "b", "c"}
	good := []Batch{{"1", "S", []string{"a", "b"}}, {"2", "S", []string{"c"}}}
	ref := map[string]string{"a": "1", "b": "1", "c": "2"}
	for _, tc := range []struct {
		name  string
		extra []Batch
		ref   map[string]string
		want  []string
	}{
		{"tập sạch", nil, ref, []string{}},
		{"lô thừa VerifySet không thấy", []Batch{{"3", "S", []string{"b"}}}, ref, []string{"3"}},
		{"ref không có refbatch", nil, map[string]string{"a": "1", "b": "1"}, []string{"2"}},
		{"refbatch trỏ lô khác", nil, map[string]string{"a": "1", "b": "2", "c": "2"}, []string{"1"}},
		{"ref ngoài tập", []Batch{{"3", "S", []string{"z"}}}, map[string]string{"a": "1", "b": "1", "c": "2", "z": "3"}, []string{"3"}},
		{"ref thuộc hai lô, lô tập khác", []Batch{{"3", "T", []string{"c"}}}, ref, []string{"3"}},
		{"lô khai tập khác nhưng được refbatch đỡ", []Batch{{"3", "T", []string{"a"}}}, map[string]string{"a": "3", "b": "1", "c": "2"}, []string{"1", "3"}},
		{"lô không có ref", []Batch{{"3", "S", nil}}, ref, []string{"3"}},
		{"lô của tập khác, không đụng tập", []Batch{{"3", "T", []string{"z"}}}, ref, []string{}},
		{"ID rỗng và thiếu refbatch", []Batch{{"", "S", []string{"z"}}}, ref, []string{""}},
	} {
		got := StrayBatches("S", set, append(slices.Clone(good), tc.extra...), tc.ref)
		if !reflect.DeepEqual(got, tc.want) {
			t.Errorf("%s: %q, cần %q", tc.name, got, tc.want)
		}
	}
	// ID rỗng khớp với giá trị zero của map: phải xét cả việc khóa có tồn tại.
	if got := StrayBatches("S", set, []Batch{{"", "S", []string{"a"}}}, nil); !reflect.DeepEqual(got, []string{""}) {
		t.Errorf("thiếu refbatch với ID rỗng: %q", got)
	}
}

// naiveStray: bản thứ hai, đơn giản, viết theo từng điều kiện.
func naiveStray(setID string, setRefs []string, batches []Batch, refBatch map[string]string) []string {
	in := map[string]bool{}
	for _, r := range setRefs {
		in[r] = true
	}
	bad := map[string]bool{}
	for _, b := range batches {
		related, supported := b.SetID == setID, 0
		for _, r := range b.Refs {
			related = related || in[r]
			for k, v := range refBatch {
				if k == r && v == b.BatchID && in[r] {
					supported++
				}
			}
		}
		if related && (b.SetID != setID || len(b.Refs) == 0 || supported != len(b.Refs)) {
			bad[b.BatchID] = true
		}
	}
	out := []string{}
	for id := range bad {
		out = append(out, id)
	}
	sort.Strings(out)
	return out
}

func TestStrayBatchesRandom(t *testing.T) {
	rng := rand.New(rand.NewSource(1))
	refs, ids := []string{"a", "b", "c", "d", "e"}, []string{"1", "2", "3", ""}
	pick := func(v []string) string { return v[rng.Intn(len(v))] }
	found := [2]int{}
	for n := 0; n < 20000; n++ {
		set := refs[:rng.Intn(len(refs))]
		var batches []Batch
		for i := 0; i < rng.Intn(4); i++ {
			b := Batch{BatchID: pick(ids), SetID: pick([]string{"S", "S", "T"})}
			for j := 0; j < rng.Intn(3); j++ {
				b.Refs = append(b.Refs, pick(refs))
			}
			batches = append(batches, b)
		}
		ref := map[string]string{}
		for _, r := range refs {
			if rng.Intn(3) > 0 {
				ref[r] = pick(ids)
			}
		}
		got, want := StrayBatches("S", set, batches, ref), naiveStray("S", set, batches, ref)
		if !reflect.DeepEqual(got, want) {
			t.Fatalf("set=%v batches=%+v ref=%v: %q, cần %q", set, batches, ref, got, want)
		}
		found[min(len(got), 1)]++
	}
	if found[0] < 100 || found[1] < 100 {
		t.Errorf("dữ liệu ngẫu nhiên lệch: %v", found)
	}
}
