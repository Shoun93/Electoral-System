// statetamper <stateLeveldb> <danh sách: "edit|delete|read <commit>" mỗi dòng>: sửa world state của một peer đã dừng.
package main

import (
	"bufio"
	"bytes"
	"fmt"
	"os"
	"strings"

	"github.com/syndtr/goleveldb/leveldb"
	"github.com/syndtr/goleveldb/leveldb/opt"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func main() {
	db, err := leveldb.OpenFile(os.Args[1], &opt.Options{ErrorIfMissing: true})
	must(err)
	defer db.Close()
	f, err := os.Open(os.Args[2])
	must(err)
	n := map[string]int{}
	for s := bufio.NewScanner(f); s.Scan(); {
		p := strings.Fields(s.Text())
		key := []byte("electionchannel\x00dballot\x00ballotcommit:" + p[1])
		v, err := db.Get(key, nil)
		must(err)
		switch p[0] {
		case "edit":
			w := bytes.Replace(v, []byte("Org2MSP"), []byte("Org1MSP"), 1)
			if bytes.Equal(v, w) {
				panic("nothing to edit")
			}
			must(db.Put(key, w, &opt.WriteOptions{Sync: true}))
		case "delete":
			must(db.Delete(key, &opt.WriteOptions{Sync: true}))
		}
		n[p[0]]++
	}
	fmt.Println(n)
}
