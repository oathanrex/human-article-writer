# Why I stopped fearing git rebase

Rebase scared me for two years because a friend once lost an afternoon of commits to it. The scary part, it turns out, is almost always force pushing to a shared branch.

## What rebase actually does

It sets your commits aside, moves your branch to the tip of main, then replays them one by one. If one of your commits touches the same line as someone else's change, git stops and asks you to sort it out. That's the whole mystery.

## The one rule I follow

I never rebase a branch other people have pulled. On my own feature branches I rebase onto main every morning, which keeps the final merge boring. When something goes wrong, `git reflog` still holds the old tip for about 90 days, so the work is rarely gone.
