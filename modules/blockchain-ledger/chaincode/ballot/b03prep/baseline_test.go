package b03prep

import (
	"go/ast"
	"go/parser"
	"go/token"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

// Gói này chưa được nối vào chaincode: không file nào của chaincode được import nó.
func TestChaincodeDoesNotImportThisPackage(t *testing.T) {
	scanned := map[string]bool{}
	for _, pattern := range []string{"../*.go", "../merkle/*.go"} {
		files, err := filepath.Glob(pattern)
		if err != nil {
			t.Fatal(err)
		}
		for _, file := range files {
			f, err := parser.ParseFile(token.NewFileSet(), file, nil, parser.ImportsOnly)
			if err != nil {
				t.Fatal(err)
			}
			scanned[filepath.ToSlash(file)] = true
			for _, imp := range f.Imports {
				if path, _ := strconv.Unquote(imp.Path.Value); strings.HasSuffix(path, "/b03prep") {
					t.Errorf("%s import %s", file, path)
				}
			}
		}
	}
	if !scanned["../main.go"] {
		t.Errorf("chưa quét main.go: %v", scanned)
	}
}

// Chốt chặn và ba hàm bị tắt, nguyên văn như ở f804931. Chỉ sửa khi B03 được PM duyệt.
func TestDisabledFunctionsUnchanged(t *testing.T) {
	src, err := os.ReadFile("../main.go")
	if err != nil {
		t.Fatal(err)
	}
	fset := token.NewFileSet()
	file, err := parser.ParseFile(fset, "main.go", src, parser.ParseComments)
	if err != nil {
		t.Fatal(err)
	}
	got := map[string]string{}
	for _, d := range file.Decls {
		if fn, ok := d.(*ast.FuncDecl); ok && fn.Doc != nil {
			got[fn.Name.Name] = string(src[fset.Position(fn.Doc.Pos()).Offset:fset.Position(fn.End()).Offset])
		}
	}
	for name, want := range baselineText {
		if got[name] != want {
			t.Errorf("%s đã đổi:\n%s", name, got[name])
		}
	}
}

var baselineText = map[string]string{
	"disabledPendingB03": `// disabledPendingB03 tắt mọi thao tác đóng, xác nhận rỗng hoặc thay thế một tập, vì chưa có phê duyệt của Org3
// gắn với đúng nội dung cuối cùng của tập (Q-04, PD-30 = b). Phải là câu lệnh đầu tiên của hàm; không thêm cờ hay
// cấu hình để bật lại. Thân cũ của ba hàm dưới đây nằm trong lịch sử Git; B03 viết lại.
func disabledPendingB03() error {
	return errors.New("DISABLED_PENDING_B03_Q04")
}`,
	"AttestEmptySet": `// AttestEmptySet: bị tắt cho đến B03.
func (c *BallotChaincode) AttestEmptySet(ctx contractapi.TransactionContextInterface, setID string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	return disabledPendingB03()
}`,
	"CommitBatch": `// CommitBatch: bị tắt cho đến B03. Logic chia lô nằm ở commitBatch, chỉ test gọi.
func (c *BallotChaincode) CommitBatch(ctx contractapi.TransactionContextInterface, batchID, setID, refsJSON string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	return disabledPendingB03()
}`,
	"ProposeSupersedeExpectedSet": `// ProposeSupersedeExpectedSet: bị tắt cho đến B03.
func (c *BallotChaincode) ProposeSupersedeExpectedSet(ctx contractapi.TransactionContextInterface, oldSetID, newSetID, refsJSON, reason string) error {
	if err := disabledPendingB03(); err != nil {
		return err
	}
	return disabledPendingB03()
}`,
}
