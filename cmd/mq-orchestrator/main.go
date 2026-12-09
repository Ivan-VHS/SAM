package main

import (
	"fmt"
	"strings"
)

type PR struct {
	Repo  string
	ID    string
	Title string
}

func BisectBatch(prs []PR, testFn func(batch []PR) bool) (*PR, int) {
	if len(prs) == 0 || testFn(prs) {
		return nil, 1
	}
	steps := 1
	low, high := 0, len(prs)-1
	for low < high {
		steps++
		mid := low + (high-low)/2
		if testFn(prs[low : mid+1]) {
			low = mid + 1
		} else {
			high = mid
		}
	}
	return &prs[low], steps
}

func main() {
	batch := []PR{
		{Repo: "Ivan-VHS/DAK", ID: "PR-1001", Title: "feat(shell): harden main ruleset"},
		{Repo: "Ivan-VHS/Reaper", ID: "PR-1002", Title: "fix(policy): enforce signed commits"},
	}
	culprit, steps := BisectBatch(batch, func(sub []PR) bool {
		for _, p := range sub {
			if strings.Contains(p.ID, "PR-1002") {
				return false
			}
		}
		return true
	})
	if culprit != nil {
		fmt.Printf("Culprit %s in %s isolated in %d step(s)\n", culprit.ID, culprit.Repo, steps)
	}
}
