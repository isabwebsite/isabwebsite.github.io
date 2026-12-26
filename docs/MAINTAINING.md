# Keep the journal going

You do not need to write code. Your role is to choose useful material, check the facts and review the preview. An AI tool that can edit project files can handle the website changes.

The website opens in **English**. Keep new notes and the main maintenance instructions in English, with other language versions where available. The journal is independently edited by students. Links to school resources are welcome; do not present the journal as an official school website.

Share the [English homepage](https://isabwebsite.github.io/) or the [language directory](https://isabwebsite.github.io/directory/) when listing the guide on a campus page. Each publication rebuilds the public sitemap and the links between language editions. Anyone can reach the published pages without a Google account. Google decides which pages to index. Future editors can update the homepage titles and introductions in `theme/dashboard.json`.

## Edit in your browser

Sign in to GitHub with your own account. A club organization owner can grant you **Write** access to edit the repository, or the **Owner** role if you are taking over administration. Keep a second current committee member as an owner for continuity.

1. Open the [articles by language](https://github.com/isabwebsite/isabwebsite.github.io/tree/main/content), [monthly events](https://github.com/isabwebsite/isabwebsite.github.io/blob/main/theme/monthly-events.json) or [dashboard translations](https://github.com/isabwebsite/isabwebsite.github.io/blob/main/theme/dashboard.json). For an article, select its language, topic folder and Markdown file.
2. Select **Edit this file** (the pencil), make the change, and use **Preview** to review it. For events and dashboard translations, keep the existing JSON keys and punctuation.
3. Select **Commit changes**, choose a new branch and open a pull request. Once **Check website** passes, a maintainer with write access can merge it. **Publish website** then updates the existing public address. Open the changed page after publication.

The monthly events list is stored in the club repository. An outgoing editor’s personal reminders or ChatGPT schedules stay in that account. Incoming editors can update the list directly and set up their own reminder if needed.

Edit an event once in `theme/monthly-events.json`. Use the organizer’s spelling for the title and venue so readers can find them on maps and ticket sites. Each entry in `sessions` has a date and optional Iowa local times. A slash joins the two ends of a continuous range. Two separate times, such as `["13:00", "16:00"]`, are two performances. Give different days their own sessions when the hours differ. Omit an unconfirmed time. The build formats the dates and hours in all eleven languages, including when JavaScript is off.

Use `admission` for confirmed ticket requirements and `tickets_open` for an announced release date, time and official link. By default, the event appears in the monthly calendar. Set `sections` to `["events", "winter"]` to also feature it in winter break, or to `["winter"]` for a winter outing outside the three cities. One edit updates each place where that event appears.

Add `"broadway"` or `"sports"` alongside `"events"` to list a performance or game on its own topic page as well. Hancher identifies its Broadway Series in the official listing. Check the host city, arena and Iowa local time on the home team's schedule. Keep neutral-site and away games out of a home-game listing. Put the organizer’s information page in `url` and the official single-game or performance ticket page in `tickets`. For a Hancher performance with a confirmed limited upper-balcony student and youth price, put the advertised dollar amount in `student_balcony_usd`. Other discounts need their own verified wording.

## Update international student resources

The homepage tile opens the resource directory at `/<language>/explore/careers/`. Its address stays the same for older bookmarks. Use `theme/dashboard.json` for the tile and `theme/student-resources.json` for the directory and its results in All notes.

1. Find the office in `groups`. Keep its key so links such as `#resource-handshake` keep working. Check the official page for eligibility and the actual next step. Use the service provider’s own information page that works before sign-in. For shopping or reuse, distinguish buying, consignment and donations.
2. Change the office name, URL, search terms or optional guide in that one record. A guide points to an article key, optionally followed by a section such as `practical/student-support#section-3`. The builder finds the reader’s language. The `topic` must match an existing notebook category.
3. For a new office, add a short action with the same key in every language under `translations` → `tasks`. Keep the English names students will see on forms. Change the directory’s `checked` date only after checking all listed services.
4. Test an English abbreviation and a local search term in both the directory and All notes. Follow the result, change languages and confirm that the same office is in view. The directory also works without JavaScript.

The shopping page links to `#help-reuse` and `#help-benefits`. Keep these group names stable. The graduation group automatically adds a checkbox for each task. The browser stores only the checked item keys in the current tab for the session. Never add personal information, account numbers or individual dates to the checklist.

## Copy this into your AI tool

The sports page includes an American football season preview in `theme/football.json`, grouped by year. Verify the current schedule on Hawkeye Athletics. When kickoff is announced, add the Iowa local time to the session and remove `time_notice`. The campus gym journal lives in `content/<lang>/journal/campus-gym.md` and is linked from each dashboard.

> Please read README.md, AGENTS.md and docs/MAINTAINING.md first. Help me update the ISAB Everyday Journal. English is the default language. Edit the article source files in content, keep existing article addresses and preserve image credits. Check new facts against the original sources; distinguish the writing date from the date the sources were actually checked. Build the website, run its checks and open a local preview. Explain what changed in plain English and tell me about anything you could not verify. Keep this update on a working branch until I approve publication. Do not ask me to paste passwords, access tokens or recovery codes.
>
> What I want to change: …
>
> Sources or notes I can provide: …

## Write for readers in each language

Read a translated page on its own. Its heading should tell a student what they can do, and the first paragraph should explain where to start. Use the same form of address in the title, summary, and instructions. Read adjacent sentences together, especially around links: translating a sentence in pieces can change its meaning.

Keep the names readers will actually see on a sign, ticket, or campus form. Explain a term in the local language on first use when needed. Check airport codes, destinations, amounts, eligibility, and deadlines against the source after rewriting. Review a short passage on the published page as well as in the manuscript.

## Update an article

1. Open the latest version of the [club repository](https://github.com/isabwebsite/isabwebsite.github.io) in your AI tool. A tool that can only read a link may not be able to save changes.
2. Describe the change and provide useful source links. English articles live in `content/en/`; Chinese articles live in `content/zh/`.
3. Ask the AI to run `python3 tools/build.py`, then `python3 tools/check.py`, and start `python3 tools/preview.py --no-browser`. It should give you the local preview address. Some computers use `python` instead of `python3`.
4. Read the changed page. Check its title, sources, dates, costs and links. Try the language menu and a narrow window. Automated checks do not verify every claim or external website.
5. Ask the AI to save the change on a working branch and open a pull request. This is a proposed update you can review before it becomes public.
6. When you approve it and **Check website** has passed, merge into `main`. **This automatically publishes the update.** Wait for **Publish website** to succeed, then open the real website and check the result.

Use [the English article template](ARTICLE_TEMPLATE.md) for a new note. Ask the AI to replace every placeholder, including the dates and links. Keep `kind` and `slug` stable after publication so shared links continue to work.

## Update the handbook

Share [the handbook link](https://isabwebsite.github.io/handbook/) with students. Keep that address on posters and in messages so the next committee can select a new edition without reprinting them.

Open the [English handbook folder](../content/en/handbook/) or [Chinese handbook folder](../content/zh/handbook/). For a change to one topic, edit its own file. For example, printing instructions live in `phone-internet.md`. The edition file contains the introduction and links. Its last section appears at the top of the webpage. Each `###` heading there starts a topic group. Each bullet starts with a main link, followed by optional shortcuts separated by ` · `.

Copy this request into your AI tool and replace the words in brackets.

> Update [topic] using [source link] in the current handbook selected by theme/editorial.json. Write the first useful action in plain English and Chinese. Check the dated source and any costs, eligibility or login. Preserve the edition PDF, credits, existing links and section numbers. Keep the topic index at #section-7 and check the corresponding sections in every available language. Tell me which translations still need review. Show me the local preview on mobile and desktop before publishing.

When the edition changes, ask the AI to check every return link, the homepage, the PDF date and the short handbook links. A web edit does not change the attached PDF.

### Help readers find the guide

Keep using `YYYY-MM-DD` for the `edited` field. If the precise edit time is known, a timestamp with its UTC offset also works. An AI editor can read the time from the corresponding content commit. Never use the build time. The page and sitemap display the day. Only a verified timestamp goes into the article’s search metadata. Each edition uses its actual handbook cover.

Try the [Google Rich Results Test](https://search.google.com/test/rich-results) with a public handbook URL. A successful fetch means the test could read the page. It does not confirm Google has indexed it.

Share [the English handbook](https://isabwebsite.github.io/handbook/) or choose a [language-specific link](https://isabwebsite.github.io/directory/). These addresses keep working when the PDF changes. The build keeps older edition URLs readable and tells search engines which address to use. Each article’s `edited` date supplies its sitemap update date. Change it only when you make a meaningful edit.

If the committee has a transferable Google account, use a [Search Console URL-prefix property](https://support.google.com/webmasters/answer/9008080) for `https://isabwebsite.github.io/`. Verify with that account, submit [sitemap.xml](https://isabwebsite.github.io/sitemap.xml) and [inspect sample URLs](https://support.google.com/webmasters/answer/9012289) including the handbook in two languages. A sitemap can help discovery but cannot guarantee indexing. Never put a password or account recovery code in this project.

### Check the travel guide

Use the [English travel guide](../content/en/handbook/f-1-travel.md) and the corresponding translations. Recheck the linked immigration and consular sources before changing rules. Keep the link in the third section of the arrival checklist so older bookmarks still lead readers to the guide. Route personal cases to an adviser.

### Before each orientation

Copy this request into your AI tool.

> Check the [arrival dates](https://international.uiowa.edu/ISSS/new-students/orientation-dates) and [Small Group instructions](https://international.uiowa.edu/ISSS/new-students/orientation-overview). Update the [orientation article](../content/en/handbook/orientation.md) and its translations, including each `spotlight` line. Set `handbook_feature_until` in `theme/editorial.json` to the last day of orientation in Iowa City. Update the matching entry in `theme/monthly-events.json`. Keep each student's meeting time and room private. Direct readers to their personal iHawk schedules. Check each language on the homepage, in the handbook and on the calendar. Show the preview before publishing.

## What the files mean

| Location | Purpose |
| --- | --- |
| `content/en/` | Editable English articles: one text file per article |
| `content/zh/` | Chinese versions |
| `assets/` | Images and their source credits |
| `theme/editorial.json` | Curated homepage recommendations |
| `theme/`, `tools/` | Website appearance and generation tools |
| `.github/workflows/` | Automatic checking and publishing |
| `dist/` | Generated webpages; rebuilt when you preview |

Edit the articles, then regenerate the website. Do not edit `dist` directly or rerun `tools/import_existing.py`, which is only a record of the original import.

The article's `edited` date records a writing change. Its `checked` date records when someone actually reviewed the sources. A language or layout change does not refresh the facts. Describe a free tier, trial or paid option accurately, and do not invent first-person experience.

## If something goes wrong

If a check fails, ask the AI to read the failed step and fix it. The publishing workflow stops when generation or checks fail, leaving the previously published site in place.

To undo an update, ask the AI to revert that particular change, preview the result and submit it as another update. Preserve other people's later work. Once approved and merged into `main`, the corrected version is published normally.

The `PUBLISH_SITE` repository variable is currently `true`. Setting it to `false` pauses future automatic publishing; it does not remove the live website or stop a run already in progress. Changing it back to `true` does not itself publish: run **Publish website** or merge an approved update.

## Hand over to the next committee

Keep the same club organization, repository and website address. Each maintainer uses their own GitHub login and AI tool. Give article editors repository **Write** access; appoint at least two trusted current committee members as organization **Owners** so they can manage the next handover.

Before the old committee leaves, have the next maintainer independently make a small change, preview it, publish an approved update and restore the original wording. Update the club contact email before the old address stops working. A contact email does not automatically give its owner GitHub access.

Give the next committee the website link, repository link and a complete project backup. Keep account recovery information separately, outside the public repository and AI chats. Remove departing administrators after the handover works.

The site uses GitHub Pages under the club's Free organization plan. No personal publishing token or AI subscription is built into the website. AI services may have their own fees. The old Netlify project was permanently deleted on November 6, 2026, after a backup of its published files. Its old address no longer serves the journal; use the GitHub Pages address.
