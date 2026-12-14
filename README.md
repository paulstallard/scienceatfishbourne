# Science at Fishbourne

## Playbook

### Update after a meeting

Update the local repo

``` bash
git fetch
git pull
```

- Edit `talks.yaml` (field list at top of file)
    - Add categories to the talk just given
    - Fill in the next talk if known (placeholder entries already exist)
    - Add `- date:` entries for the new year's meetings when known
- Run `make` (talks up to and including today become previous;
  updates the future dates on the home page;
  makes a placeholder poster for the next talk if it has none)
    - To prepare in advance: `uv run scripts/talkpages.py --as-of YYYY-MM-DD`
    - Poster needs PT Sans font, on Debian: `sudo apt install fonts-paratype`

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

- Convert the review to markdown and save it to `reviews/_YYYY-MM.qmd`

  eg `pandoc review.docx -t markdown -o reviews/_YYYY-MM.qmd`

  For embedded images, use `pandoc --extract-media=DIR ...`, move the images and fix the links in the md
- Run `make` (replaces "Coming soon..." with the review)


## Staging a change to happen later (eg while away)

- Make, stage and commit changes on Pi.
- `crontab -e` to edit the crontab
- Add a line (this is midday on 22 June)

  `0 12 22 6 * cd /home/paul/websites/scienceatfishbourne && /usr/bin/git push`
- Remove the line sometime in the following year...
