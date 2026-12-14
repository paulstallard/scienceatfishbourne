# Science at Fishbourne

## Playbook

### Update after a meeting

Update the local repo

``` bash
git fetch
git pull
```

- Edit `index.qmd`
    - Remove last meeting date from list of next meeting dates
- Edit `scripts/talk_data.py`
    - Add category/categories to the talk just given
    - Add `review_text="Coming soon..."` if not yet available
    - Fill in the next talk if known (placeholder entries already exist)
- Run `make` (talks up to and including today become previous;
  makes a placeholder poster for the next talk if it has none)
    - To prepare in advance: `python scripts/talkpages.py --as-of YYYY-MM-DD`

Update remote repo

``` bash
git status
git add .
git commit -m "Update following XXX meeting"
git push
```

### Replace placeholder poster with real poster

- Convert poster to jpg (`convert XXXX posters/YYYY-MM.jpg`).
This will overwrite the placeholder image

### Add review

- Remove the `review_text="..."` from the Talk in `scripts/talk_data.py`
- Convert the review to markdown and save it to `reviews/_YYYY-MM.qmd`

  eg `pandoc review.docx -t markdown -o reviews/_YYYY-MM.qmd`

  For embedded images, use `pandoc --extract-media=DIR ...`, move the images and fix the links in the md
- Run `python scripts/talkpages.py` (or just `make`)


## Staging a change to happen later (eg while away)

- Make, stage and commit changes on Pi.
- `crontab -e` to edit the crontab
- Add a line (this is midday on 22 June)

  `0 12 22 6 * cd /home/paul/websites/scienceatfishbourne && /usr/bin/git push`
- Remove the line sometime in the following year...
