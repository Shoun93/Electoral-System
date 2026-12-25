package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"reflect"
	"regexp"
	"sort"
	"strings"
	"testing"

	"ballot/merkle"
)

// I01b: phía Go của hợp đồng fabric_batch.json (docs/contracts/fabric_batch.schema.json, A-AC-19, T-CON-01, T-CON-02).
// Chưa có chương trình nào đọc file này lúc chạy thật, nên checkBatch chỉ là bộ kiểm trong test. Phần kiểm trên
// chaincode dùng stub giả. Theo mã nguồn, main.py gọi build_fabric_batch nên có ghi schema_version 1 và sắp refs;
// artifact của một lần chạy pipeline thật chưa được kiểm (thuộc A02).

// pythonBatch là kết quả nguyên văn của fabric_integration.build_fabric_batch với ba commitment SHA-256("0"), ("1"), ("2").
const pythonBatch = `{
 "schema_version": 1,
 "batch_id": "observed-test-3-8be871f13785b4c8",
 "set_id": "set-observed-test-3-8be871f13785b4c8",
 "refs": [
  "5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9",
  "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
  "d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35"
 ],
 "count": 3,
 "expected_root_local_only": "8be871f13785b4c81a1700459c76ac2b3ae2caebb7876c376e223c6adff98c47"
}`

// pythonPlan là kết quả nguyên văn của một lần fabric_integration.plan_registration trên pythonBatch.
const pythonPlan = `{
 "local_set_id": "set-observed-test-3-8be871f13785b4c8",
 "sets": [
  {
   "schema_version": 1,
   "function": "RegisterExpectedBallots",
   "args": [
    "set_6688250f3f7acba610cefd619b29260c",
    "[\"5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9\",\"6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b\",\"d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35\"]"
   ],
   "refs": [
    "5feceb66ffc86f38d952786c6d696c79c2dbc239dd4e91b46729d73a27fb57e9",
    "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
    "d4735e3a265e16eee03f59718b9b5d03019c07d8b6c51f90da3a666eec13ab35"
   ],
   "count": 3
  }
 ]
}`

const ledgerSetID = "set_0123456789abcdef0123456789abcdef"

type batchSchema struct {
	AdditionalProperties *bool
	Required             []string
	Properties           map[string]struct {
		Const   *int
		Pattern string
		Items   struct{ Pattern string }
	}
}

func loadSchema(t *testing.T) (s batchSchema) {
	t.Helper()
	raw, err := os.ReadFile("../../../../docs/contracts/fabric_batch.schema.json")
	must(t, err)
	must(t, json.Unmarshal(raw, &s))
	return s
}

type fabricBatch struct {
	SchemaVersion int
	BatchID       string
	SetID         string
	Refs          []string
	Count         int
	Root          *string
}

// checkBatch áp dụng schema và các quy tắc mà JSON Schema không diễn đạt được: thứ tự, count, gốc Merkle.
func checkBatch(s batchSchema, raw string) (b fabricBatch, err error) {
	var fields map[string]json.RawMessage
	if err := json.Unmarshal([]byte(raw), &fields); err != nil {
		return b, err
	}
	for name := range fields {
		if _, ok := s.Properties[name]; !ok {
			return b, fmt.Errorf("trường không khai báo %q", name)
		}
	}
	for _, name := range s.Required {
		if _, ok := fields[name]; !ok {
			return b, fmt.Errorf("thiếu trường %q", name)
		}
	}
	for name, target := range map[string]interface{}{
		"schema_version": &b.SchemaVersion, "batch_id": &b.BatchID, "set_id": &b.SetID,
		"refs": &b.Refs, "count": &b.Count, "expected_root_local_only": &b.Root,
	} {
		if value, ok := fields[name]; ok {
			if string(value) == "null" {
				return b, fmt.Errorf("%s là null", name)
			}
			if err := json.Unmarshal(value, target); err != nil {
				return b, fmt.Errorf("%s sai kiểu: %w", name, err)
			}
		}
	}
	if b.SchemaVersion != *s.Properties["schema_version"].Const {
		return b, errors.New("schema_version sai")
	}
	if b.BatchID == "" || b.SetID == "" {
		return b, errors.New("batch_id hoặc set_id rỗng")
	}
	ref := regexp.MustCompile(s.Properties["refs"].Items.Pattern)
	for i, r := range b.Refs {
		if !ref.MatchString(r) {
			return b, fmt.Errorf("ref %d sai định dạng", i)
		}
		if i > 0 && b.Refs[i-1] >= r {
			return b, errors.New("refs không tăng dần nghiêm ngặt")
		}
	}
	if len(b.Refs) == 0 || b.Count != len(b.Refs) {
		return b, errors.New("refs rỗng hoặc count khác số refs")
	}
	root, err := merkle.Root(b.Refs)
	if err != nil {
		return b, err
	}
	if b.Root != nil && *b.Root != root {
		return b, errors.New("expected_root_local_only khác gốc tính lại")
	}
	return b, nil
}

func TestCON01SchemaFieldsAreTheAgreedOnes(t *testing.T) {
	s := loadSchema(t)
	var names []string
	for name := range s.Properties {
		names = append(names, name)
	}
	sort.Strings(names)
	sort.Strings(s.Required)
	if want := []string{"batch_id", "count", "expected_root_local_only", "refs", "schema_version", "set_id"}; !reflect.DeepEqual(names, want) {
		t.Errorf("trường khai báo: %v", names)
	}
	if want := []string{"batch_id", "count", "refs", "schema_version", "set_id"}; !reflect.DeepEqual(s.Required, want) {
		t.Errorf("trường bắt buộc: %v", s.Required)
	}
	if s.AdditionalProperties == nil || *s.AdditionalProperties {
		t.Error("additionalProperties phải là false")
	}
	if v := s.Properties["schema_version"].Const; v == nil || *v != 1 {
		t.Error("schema_version phải là hằng số nguyên 1")
	}
	for _, pattern := range []string{s.Properties["refs"].Items.Pattern, s.Properties["expected_root_local_only"].Pattern} {
		if pattern != "^[0-9a-f]{64}$" {
			t.Errorf("mẫu hash: %q", pattern)
		}
	}
}

// Artifact của Python dùng thẳng làm tham số chaincode: sổ cái giữ đúng refs, đúng thứ tự, và ra đúng gốc Merkle.
func TestCON01PythonBatchFeedsTheChaincode(t *testing.T) {
	batch, err := checkBatch(loadSchema(t), pythonBatch)
	must(t, err)
	if batch.Root == nil {
		t.Fatal("fixture phải có expected_root_local_only")
	}
	var raw struct{ Refs json.RawMessage }
	must(t, json.Unmarshal([]byte(pythonBatch), &raw))

	st, c, officer := b01Ledger()
	// set_id trong file không có dạng ngẫu nhiên mà sổ cái yêu cầu, nên trên sổ cái tập mang một setID khác.
	for _, ref := range batch.Refs {
		putState(t, st, "ballotcommit:"+ref, BallotCommitRecord{ref, mspCountingBoard})
	}
	must(t, c.RegisterExpectedBallots(officer, ledgerSetID, string(raw.Refs)))
	must(t, c.LockExpectedSet(ctxAs(st, mspSupervisor, roleSupervisor), ledgerSetID, batch.Count, *batch.Root))
	stored := storedSet(st, ledgerSetID)
	if stored.SetID != ledgerSetID || stored.Status != setLocked || !reflect.DeepEqual(stored.Refs, batch.Refs) || len(stored.Refs) != batch.Count {
		t.Errorf("tập trên sổ cái khác artifact: %+v", stored)
	}
	root, err := merkle.Root(stored.Refs)
	must(t, err)
	if root != *batch.Root {
		t.Errorf("gốc từ sổ cái %s khác artifact %s", root, *batch.Root)
	}
}

func TestCON01CON02InvalidBatchesRejected(t *testing.T) {
	s := loadSchema(t)
	good, err := checkBatch(s, pythonBatch)
	must(t, err)
	edit := func(name string, value interface{}) string {
		var m map[string]interface{}
		must(t, json.Unmarshal([]byte(pythonBatch), &m))
		if name != "expected_root_local_only" {
			delete(m, "expected_root_local_only") // để ca lỗi không bị bắt nhờ gốc cũ
		}
		if value == nil {
			delete(m, name)
		} else {
			m[name] = value
		}
		b, err := json.Marshal(m)
		must(t, err)
		return string(b)
	}
	if _, err := checkBatch(s, edit("expected_root_local_only", nil)); err != nil {
		t.Errorf("gốc là trường tùy chọn: %v", err)
	}
	a, b, c := good.Refs[0], good.Refs[1], good.Refs[2]
	cases := map[string]string{
		"không phải JSON": "{", "danh sách": "[]", "gốc khác": edit("expected_root_local_only", a),
		"gốc chữ hoa": edit("expected_root_local_only", strings.ToUpper(*good.Root)),
		"gốc null":    strings.Replace(pythonBatch, `"`+*good.Root+`"`, "null", 1),
		"refs rỗng":   edit("refs", []string{}), "refs là chuỗi": edit("refs", a),
		"sai thứ tự": edit("refs", []string{b, a, c}), "ref trùng": edit("refs", []string{a, a, b}),
		"count thiếu": edit("count", 2), "count thừa": edit("count", 4), "count là chuỗi": edit("count", "3"),
		"count 3.0":        strings.Replace(pythonBatch, `"count": 3`, `"count": 3.0`, 1),
		"count null":       strings.Replace(pythonBatch, `"count": 3`, `"count": null`, 1),
		"version là chuỗi": edit("schema_version", "1"), "version 2": edit("schema_version", 2),
		"version true":  edit("schema_version", true),
		"version 1.0":   strings.Replace(pythonBatch, `"schema_version": 1`, `"schema_version": 1.0`, 1),
		"batch_id rỗng": edit("batch_id", ""), "set_id là số": edit("set_id", 7),
	}
	for _, name := range s.Required {
		cases["thiếu "+name] = edit(name, nil)
	}
	// Trường bí mật, tên file, vị trí và mọi trường lạ (T-CON-02, T-XA-07); tên khác hoa thường cũng là trường lạ.
	for _, name := range []string{"salt", "image_sha256", "filename", "index", "pseudo_id", "model_sha256", "Refs"} {
		cases["thừa "+name] = edit(name, "x")
	}
	for name, ref := range badRefs(a) {
		cases["ref "+name] = edit("refs", []string{ref, b, c})
	}
	for name, raw := range cases {
		if raw == pythonBatch {
			t.Errorf("%s: ca kiểm không đổi gì", name)
		}
		if _, err := checkBatch(s, raw); err == nil {
			t.Errorf("%s: phải bị từ chối", name)
		}
	}
}

func badRefs(ref string) map[string]string {
	return map[string]string{
		"63 ký tự": ref[1:], "65 ký tự": ref + "0", "chữ hoa": strings.ToUpper(ref), "0x": "0x" + ref[2:],
		"không phải hex": "g" + ref[1:], "xuống dòng": ref + "\n", "khoảng trắng": " " + ref[1:], "rỗng": "",
	}
}

// Chaincode tự từ chối ref sai định dạng, ref trùng, tập rỗng và refs không tăng dần.
func TestCON01WhatTheChaincodeEnforcesItself(t *testing.T) {
	batch, err := checkBatch(loadSchema(t), pythonBatch)
	must(t, err)
	st, c, officer := b01Ledger()
	a, b := batch.Refs[0], batch.Refs[1]
	rejected := map[string]string{"rỗng": "[]", "null": "null", "trùng": refsArg(a, a), "không phải danh sách": `"` + a + `"`, "sai thứ tự": refsArg(b, a)}
	for name, ref := range badRefs(a) {
		rejected["ref "+name] = refsArg(ref)
	}
	for name, refs := range rejected {
		t.Run(name, func(t *testing.T) {
			mustReject(t, st, func() error { return c.RegisterExpectedBallots(officer, ledgerSetID, refs) })
		})
	}

	must(t, c.RegisterExpectedBallots(officer, ledgerSetID, refsArg(a, b)))
	if stored := storedSet(st, ledgerSetID); !reflect.DeepEqual(stored.Refs, []string{a, b}) {
		t.Fatalf("chaincode phải giữ đúng refs đã nhận: %v", stored.Refs)
	}
}

// Kế hoạch đăng ký của Python đi thẳng vào chaincode: tham số dùng nguyên văn, tập khóa được.
func TestCON01PythonPlanRegistersAndLocks(t *testing.T) {
	batch, err := checkBatch(loadSchema(t), pythonBatch)
	must(t, err)
	var plan struct {
		LocalSetID string `json:"local_set_id"`
		Sets       []struct {
			Function string
			Args     []string
		}
	}
	must(t, json.Unmarshal([]byte(pythonPlan), &plan))
	if plan.LocalSetID != batch.SetID || len(plan.Sets) != 1 || plan.Sets[0].Function != "RegisterExpectedBallots" || len(plan.Sets[0].Args) != 2 {
		t.Fatalf("kế hoạch không đúng dạng: %+v", plan)
	}
	st, c, officer := b01Ledger()
	for _, ref := range batch.Refs {
		putState(t, st, "ballotcommit:"+ref, BallotCommitRecord{ref, mspCountingBoard})
	}
	setID := plan.Sets[0].Args[0]
	must(t, c.RegisterExpectedBallots(officer, setID, plan.Sets[0].Args[1]))
	must(t, c.LockExpectedSet(ctxAs(st, mspSupervisor, roleSupervisor), setID, batch.Count, *batch.Root))
	if stored := storedSet(st, setID); stored.Status != setLocked || !reflect.DeepEqual(stored.Refs, batch.Refs) {
		t.Errorf("tập trên sổ cái khác kế hoạch: %+v", stored)
	}
}

// Mẫu xuất sổ cái phải đúng những gì chaincode ghi: đổi dạng bản ghi thì test này đỏ; công cụ Python được test trên mẫu nên chỉ theo sau khi mẫu được tạo lại.
func TestB02LedgerExportSampleMatchesChaincode(t *testing.T) {
	st, c, officer := b01Ledger()
	supervisor := ctxAs(st, mspSupervisor, roleSupervisor)

	a := setupLockedSet(t, st, c, sid("a"), 5)
	must(t, c.batch(officer, bid("a1"), sid("a"), refsArg(a[:3]...)))
	must(t, c.batch(officer, bid("a2"), sid("a"), refsArg(a[3:]...)))
	b := setupLockedSet(t, st, c, sid("b"), 3)
	must(t, c.batch(officer, bid("b1"), sid("b"), refsArg(b[:2]...)))

	d := recordBallots(t, st, c, "d", 2) // d[0] đăng ký lại, d[1] để tự do
	must(t, c.RegisterExpectedBallots(officer, sid("d"), refsArg(d...)))
	must(t, c.reject(supervisor, sid("d")))
	p := []string{d[0], recordBallots(t, st, c, "p", 1)[0]}
	sort.Strings(p)
	must(t, c.RegisterExpectedBallots(officer, sid("c"), refsArg(p...)))

	must(t, c.RecordModelAnchor(ctxAs(st, mspCommission, ""), imageOf("model"), imageOf("manifest")))

	state, history := map[string]interface{}{}, map[string]interface{}{}
	for k, raw := range st.state {
		var v interface{}
		must(t, json.Unmarshal(raw, &v))
		state[k] = v
		if strings.HasPrefix(k, "batch:") {
			history[k] = []interface{}{v}
		}
	}
	raw, err := os.ReadFile("../../../../testdata/ledger_export_b02.json")
	must(t, err)
	var sample struct {
		SchemaVersion  int `json:"schema_version"`
		KeyCount       int `json:"key_count"`
		State, History map[string]interface{}
	}
	must(t, json.Unmarshal(raw, &sample))
	if sample.SchemaVersion != 1 || sample.KeyCount != len(state) {
		t.Errorf("schema_version %d, key_count %d, sổ cái có %d khóa", sample.SchemaVersion, sample.KeyCount, len(state))
	}
	for name, pair := range map[string][2]map[string]interface{}{"state": {state, sample.State}, "history": {history, sample.History}} {
		got, want := pair[0], pair[1]
		if len(got) != len(want) {
			t.Errorf("%s: %d khóa, mẫu có %d", name, len(got), len(want))
		}
		for k, v := range got {
			if !reflect.DeepEqual(v, want[k]) {
				t.Errorf("%s[%s] khác mẫu", name, k)
			}
		}
	}
}

// pythonRecords: pseudoID, commit và transient "record" nguyên văn từ fabric_integration.build_record_ballot_payload
// (salt = 32 byte 'k'), gồm mọi nhãn và các conf ở biên. conf = -0.0 cho "-0.0000" và bị từ chối; không có ở đây.
var pythonRecords = [][3]string{
	{"169b5b823c62b64ca7e5f8456a13c8d5", "53fd483256b3a0b6a39e664f13b2c219dafbe25a97c86c436d4395b859905fff",
		`{"conf":"0.0000","imageSha256":"a4e167a76a05add8a8654c169b07b0447a916035aef602df103e8ae0fe2ff390","pred":"valid"}`},
	{"f64551fcd6f07823cb87971cfb914464", "569464a29a77abc07f8403044f2d73140db0c42da0bf319ff7ec03b319ae608f",
		`{"conf":"1.0000","imageSha256":"4cd9b7672d7fbee8fb51fb1e049f690342035f543a8efe734b7b5ffb0c154a45","pred":"blank"}`},
	{"3946ca64ff78d93ca61090a437cbb6b3", "c112a4f9a5af79c21399453a1653941593ee552687713b5d2c308b2793961948",
		`{"conf":"0.5000","imageSha256":"420fce314175df402adbeae3cfbbb85665b72d8b9bc2346f463e32a82f64b114","pred":"erased"}`},
	{"43bb00d0ce7790a53b91256b370c887b", "e350855f3cc62917f21f501b4aa53c306d88e1554813a00f379341de54b712ea",
		`{"conf":"1.0000","imageSha256":"9a83c6cb1126d93de4a30715b28f1f4b26b983c57fb39e6d826d7e893ae4ee74","pred":"wrong_mark"}`},
	{"ab71fc4c8a1c4d62b9202b36ee7c07dd", "1a1b130abf416fd5a34e551359b569a876b9a8c98769580d706c63217a8e259d",
		`{"conf":"0.0000","imageSha256":"6ed5045938d710d075142228a0a53aeda721a451b46d04894f98e747211a1d38","pred":"multi_mark"}`},
	{"536c351ae15e5f5e3dc37bcc5dea8ab6", "4023d29fada88d89295ea4de90b2292757bbc71fe4af361b48a0e56130f63874",
		`{"conf":"0.1235","imageSha256":"0016cf5ed68e5a5349722594ae8f592653c761881562607a2337678a70d22260","pred":"PENDING_REVIEW"}`},
}

func TestH09PythonRecordsAreAccepted(t *testing.T) {
	st, c, officer := b01Ledger()
	for _, r := range pythonRecords {
		st.transient = map[string][]byte{"salt": []byte(testSalt), "record": []byte(r[2])}
		if err := c.RecordBallot(officer, r[0], r[1]); err != nil {
			t.Errorf("%s: %v", r[2], err)
		}
	}
}
