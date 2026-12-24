// Package merkle tính gốc Merkle của một lô phiếu. Thư viện chuẩn, không phụ thuộc Fabric.
// v2 — domain-separated (chống nhầm lá với nút), không nhân đôi lá lẻ (chống trùng gốc
// kiểu [a,b,c] == [a,b,c,c]). Phải khớp với src/merkle.py của pipeline.
//
//	leaf = SHA-256(0x00 || commitment_32byte)
//	node = SHA-256(0x01 || left || right)
//	số nút lẻ ở một tầng: nút cuối đẩy lên tầng sau, không băm lại, không nhân đôi.
//	không có lá nào: lỗi (lô rỗng phải qua AttestEmptySet, không qua Merkle).
package merkle

import (
	"crypto/sha256"
	"encoding/hex"
	"errors"
)

const (
	leafTag byte = 0x00
	nodeTag byte = 0x01
)

// isLowerSHA256Hex kiểm tra chuỗi có đúng 64 ký tự hex chữ thường theo PD-14.
func isLowerSHA256Hex(h string) bool {
	if len(h) != sha256.Size*2 {
		return false
	}
	for i := 0; i < len(h); i++ {
		c := h[i]
		if !((c >= '0' && c <= '9') || (c >= 'a' && c <= 'f')) {
			return false
		}
	}
	return true
}

// Root trả về gốc Merkle (hex) của danh sách lá dạng hex chữ thường (mỗi lá là SHA-256 hex 64 ký tự, ví dụ một commitment).
func Root(leavesHex []string) (string, error) {
	if len(leavesHex) == 0 {
		return "", errors.New("danh sách lá rỗng: lô rỗng phải dùng cơ chế xác nhận riêng, không qua Merkle")
	}
	level := make([][]byte, 0, len(leavesHex))
	for _, h := range leavesHex {
		if !isLowerSHA256Hex(h) {
			return "", errors.New("lá Merkle phải là chuỗi SHA-256 hex chữ thường 64 ký tự (PD-14)")
		}
		b, err := hex.DecodeString(h)
		if err != nil || len(b) != sha256.Size {
			return "", errors.New("lá Merkle phải là chuỗi SHA-256 hex chữ thường 64 ký tự (PD-14)")
		}
		leaf := sha256.Sum256(append([]byte{leafTag}, b...))
		level = append(level, leaf[:])
	}
	for len(level) > 1 {
		next := make([][]byte, 0, (len(level)+1)/2)
		i := 0
		for ; i+1 < len(level); i += 2 {
			s := sha256.Sum256(append(append([]byte{nodeTag}, level[i]...), level[i+1]...))
			next = append(next, s[:])
		}
		if i < len(level) {
			// lá/nút lẻ cuối cùng ở tầng này: đẩy lên nguyên trạng, không băm lại, không nhân đôi.
			next = append(next, level[i])
		}
		level = next
	}
	return hex.EncodeToString(level[0]), nil
}
