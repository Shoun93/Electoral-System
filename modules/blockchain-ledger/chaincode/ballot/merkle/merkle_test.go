package merkle

import (
	"crypto/sha256"
	"encoding/hex"
	"testing"
)

func leaf(s string) string {
	h := sha256.Sum256([]byte(s))
	return hex.EncodeToString(h[:])
}

// Các vector này cũng được kiểm trong tests/test_units.py của pipeline Python (TestMerkle).
// a,b,c,d,e là commitment giả lập (ở đây chỉ là SHA-256 của một ký tự, cho tiện lặp lại).
var (
	va = leaf("a")
	vb = leaf("b")
	vc = leaf("c")
	vd = leaf("d")
	ve = leaf("e")
)

func TestVector3(t *testing.T) {
	got, err := Root([]string{va, vb, vc})
	if err != nil {
		t.Fatal(err)
	}
	const want = "cac3d448d4e20a2ad5eae1f500e63c2a7f9217cd14572ba7fd22e26dc1ec2648"
	if got != want {
		t.Fatalf("root=%s want=%s", got, want)
	}
}

func TestVector1(t *testing.T) {
	got, err := Root([]string{va})
	if err != nil {
		t.Fatal(err)
	}
	const want = "a23bd5b06da9048238a65b3f1d9d0b9e15fae3dde262688e6489aa4c763d1820"
	if got != want {
		t.Fatalf("root=%s want=%s", got, want)
	}
	// domain separation: gốc một lá PHẢI khác chính lá đó (lá luôn được băm qua leafTag).
	if got == va {
		t.Fatal("gốc một lá không được trùng với lá thô — thiếu domain separation")
	}
}

func TestVector4(t *testing.T) {
	got, err := Root([]string{va, vb, vc, vd})
	if err != nil {
		t.Fatal(err)
	}
	const want = "3baac34fdbf4f2297a37c0613822d0c48efdcd6602ca7a4f48ceb31339ffb3d5"
	if got != want {
		t.Fatalf("root=%s want=%s", got, want)
	}
}

func TestVector5OddLeafNotDuplicated(t *testing.T) {
	got, err := Root([]string{va, vb, vc, vd, ve})
	if err != nil {
		t.Fatal(err)
	}
	const want = "4dc1abc938a0141a3c7cd1fed88948c35c4452e7e8aff9b1503eb5100a2c77b3"
	if got != want {
		t.Fatalf("root=%s want=%s", got, want)
	}
	// [a,b,c] không được trùng gốc với [a,b,c,c]: nhân đôi lá cuối đã bị loại bỏ.
	rootDup, err := Root([]string{va, vb, vc, vc})
	if err != nil {
		t.Fatal(err)
	}
	root3, _ := Root([]string{va, vb, vc})
	if rootDup == root3 {
		t.Fatal("[a,b,c] và [a,b,c,c] không được cùng gốc")
	}
}

func TestEmptyIsRejected(t *testing.T) {
	if _, err := Root(nil); err == nil {
		t.Fatal("lô rỗng phải bị từ chối, không trả về gốc ngầm định")
	}
}

func TestRejectsBadLeaf(t *testing.T) {
	if _, err := Root([]string{"zz"}); err == nil {
		t.Fatal("expected error")
	}
}

func TestDuplicateLeafValue(t *testing.T) {
	// hai lá giống hệt nhau vẫn tính được gốc (phát hiện trùng là việc của tầng đăng ký expected set,
	// không phải của thư viện Merkle thuần) — chỉ xác nhận không panic và không rỗng.
	got, err := Root([]string{va, va})
	if err != nil {
		t.Fatal(err)
	}
	if got == "" {
		t.Fatal("gốc rỗng")
	}
}

func TestReorderedInputDiffersFromOriginal(t *testing.T) {
	r1, _ := Root([]string{va, vb, vc})
	r2, err := Root([]string{vc, vb, va})
	if err != nil {
		t.Fatal(err)
	}
	if r1 == r2 {
		t.Fatal("thứ tự lá khác nhau phải cho gốc khác nhau (thứ tự là một phần dữ liệu được cam kết)")
	}
}
