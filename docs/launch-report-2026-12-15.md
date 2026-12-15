# Prairie Sums (formerly MathSprout): launch report, Dec 15, 2026

Branch `prairie-sums` (8 commits on top of `main`, head `c3734c5`). **Not pushed and not deployed.** GitHub refused the push from this session (Claude has no GitHub access to `Azamatuz/mathsprout`). The commits are in `handoff/prairie-sums.bundle` and `handoff/patches/`. See "How to get the code" at the end.

---

## 1. P0 blockers

### What's live right now (verified, not guessed)
- **Live = commit `c13301a` (PR #4, Nov 28).** The live JavaScript file `main-Cj9a5i4m.js` matches a local build of `c13301a` byte for byte. The newer commits on `main` were never deployed: `978f34d` (Nov 29, CSS) and PR #5 (`b3ed726`, Dec 9).
- `/api/version` returns **404 live**, because it arrived with PR #5. So the live site is missing every PR #5 fix: blank loads, the "Soon" tiles, 0×/1× tables, timer pause, answers kept on reload, visible stars and Canada-first sign-up.
- GitHub CI passed on every commit after `c13301a`, including the Docker build. **So the Nov 29 deploy failure is on Render's side, not in the code.** Only Render's deploy log can say why (Render → service → Events → the failed deploy → Logs). I can't see Render from here.

### Cold start (measured today from this container)
| | first byte |
|---|---|
| Cold (service asleep) | **35.0 s** (`/api/version`, Dec 15) |
| Warm | 0.55 s (API), 1.6 s (home page) |
| After deploy | **not measured**: nothing was deployed |

### Database: Dec 29 deadline (14 days left)
`render.yaml` asks for paid plans (`basic-256mb` DB, `starter` web), but the live service sleeps, which is how Render's free web tier behaves. Your Dec 8 email is about a free database. So the live setup was **not** created from this Blueprint. I can't read your Render account to confirm the plans.

Options (prices are from the comments in `render.yaml` and are **not verified**; check render.com/pricing and convert at your card's rate):

| Option | Cost (USD/mo, unverified) | Data safe? | First load |
|---|---|---|---|
| A. Do nothing | 0 | **No: deleted after grace period** | 35 s cold |
| B. Upgrade DB only (basic-256mb) | ~6 + storage | Yes | still ~35 s cold |
| C. DB + Starter web (no sleep) | ~6 + ~7 ≈ 13 | Yes | ~0.6–1.6 s |
| D. Keep-alive pinger on the free web plan | 0 | n/a | I couldn't verify Render's current free-tier hours/rules, so I don't recommend relying on it |

**Recommendation: C before you announce anything, B at minimum before Dec 29.** Either way, take a backup first, today:
```
pg_dump "<External Database URL from Render → database → Connect>" -Fc -f prairiesums-2026-12-15.dump
```
I did not pay for or change anything.

### Exposed secret (GitGuardian, commit 3b5f95a)
- It was the **demo account password** in `seed_demo.py`. It was removed from the code in `fa78b7d` (Dec 9) but **is still in git history**. The production `SECRET_KEY` comes from Render's environment; the key in `dev.py` is a local-only placeholder.
- **What to do:** if the old demo account exists on the live database, delete it. In the Render shell:
  `python manage.py shell -c "from accounts.models import User; print(User.objects.filter(email='demo@mathsprout.test').delete())"`
  Nothing else used that password. Rewriting git history is optional once the account is gone.

---

## 2. What was built (all tests green)

| Area | Status |
|---|---|
| **Rename → Prairie Sums + wheat-stalk logo** | Done everywhere visible: app, public pages, printouts, emails, legal text, README, configs. The brand lives in `SITE_NAME` (backend) and `BRAND` (`frontend/src/strings.js`). The logo is one file, `frontend/public/logo.svg`. Guard tests block the old name and 🌱 from coming back. |
| Free plan 1 sheet/day (P1) | Built on Dec 10 (`launch-ready` branch), reviewed and kept. It's one setting, `FREE_WORKSHEETS_PER_DAY`, counted on the server. Visitors get `VISITOR_SAMPLES_PER_DAY=3`. |
| No-AI / No-Ads (P4) | On Home, Pricing and Sign-up. CA$39.99/yr is shown on the homepage tier. |
| **4 new Grade 7 skills** | Fractions as decimals (N7.3), Tables of values (P7.1), Circles (SS7.1), Mean/median/mode/range (SP7.1). Each is verified over 1,000 seeds with independent answer checks. |
| **SK outcome labels** | Codes verified against curriculum.gov.sk.ca (Dec 15). Labelled: N7.2–N7.6, P7.1, SS7.1, SP7.1. **Deliberately not labelled**: integer ×/÷, two-step equations with negatives, negative fractions and one-step equations, because Saskatchewan puts that content after Grade 7. The wording says "aligned", never "official". |
| **Saskatchewan Grade 7 Pack** | 9 sheets covering all 4 strands, with a separate answer key, 1 Letter page per sheet. |
| Bundle prices | Config only, off: `BUNDLE_PRICES` (CA$9.99 FDP, CA$14.99 SK7) and `BUNDLE_SALES_ENABLED=0`. USD prices are deliberately unset. **No bundle checkout exists**, so nothing can be charged. |
| Receipt email (test mode) | Plain text, parent only, no child data, no HTML/tracking, one link to the login-protected library. `manage.py preview_bundle_receipt` prints it and never sends. |
| Generator v3 | Old saved sheets and old Grade 7 mixed-review sheets rebuild exactly as before (tested). |

**Test results (final run):** backend **628 passed**, 0 failed; `makemigrations --check` clean; frontend **58 passed**; `npm run build` OK. Docker: no daemon in this container, so I couldn't run it. Instead, the Dockerfile's `collectstatic` step passed with production settings, and gunicorn with production settings served `/`, `/logo.svg` (image/svg+xml) and `/free-math-worksheets/grade-7/` with 200.

### Critic pass (separate reviewer, findings only)
Fixed: wrong P7.4 label · kids typing "12.56 cm" / "120°" / "13 1/2" marked wrong · demo-token salt change would have broken open visitor sheets at deploy · receipt said "reply" but came from no-reply · "no limit" setting displayed "1 a day" · fake contact address looked real · two grade labels on SK sheets.
**Known and accepted:**
1. A free account can always print the 6-sheet Times Tables sample plus its key. It's the lead magnet, and the same 6 fixed sheets every time.
2. Double-tapping "start" twice at the same instant could create 2 sheets (a race, not a loophole worth a lock now).

---

## 3. Walkthroughs (local copy of the app, real browser)

**Logged out: all passed.** Home shows the new name, logo, promise block, SK line and CA$39.99/year on the tier. On Grade 7 the SK tags show. A 12-problem sample was checked instantly, with retry. Visitor cap: 3 samples, then a friendly "Sign up free" note with no upsell. A visitor printout is 1 page with 12 problems and the new name. Sign-up defaults to Canada and shows the promise. Public pages use the new name and list the new skills. The only console errors were the 403s I triggered on purpose.

**Logged-in parent: 17/17 passed.**
- Login leads to "who is practising".
- The child does today's sheet and its retry. A second sheet gets a kind note with no upsell on the child's screen.
- The PIN is required for the parent area.
- "My printables": Times Tables is open on Free; the other packs are locked, and the API also refuses them.
- Premium: the SK pack has 9 labelled sheets. Worksheets carry no answers; the key has 12 per sheet and prints separately.
- With the parent area locked, answer keys are refused.

**Test receipt email** (preview, not sent):
```
Subject: Your Prairie Sums receipt: Saskatchewan Grade 7 Pack
To: <parent's email>          Reply-To: support@prairiesums.example
  Saskatchewan Grade 7 Pack
  9 worksheets + a separate answer key
  Paid: CA$14.99 (one time)
Your bundle is in "My printables" ... Log in to open it: <site>/printables
```

**Not tested:** real phones (Playwright desktop only), Safari, a real paper printer, Stripe (payments are off), real email sending, anything on the live site after a deploy.

---

## 4. Money: scenarios, not promises (P1)

Gross yearly revenue at **CA$39.99/yr**, before card fees and sales tax:

| Free families | 2% convert | 5% convert | 10% convert |
|---|---|---|---|
| 100 | 2 → CA$79.98 | 5 → CA$199.95 | 10 → CA$399.90 |
| 500 | 10 → CA$399.90 | 25 → CA$999.75 | 50 → CA$1,999.50 |
| 1,000 | 20 → CA$799.80 | 50 → CA$1,999.50 | 100 → CA$3,999.00 |

(Monthly at CA$4.99 = CA$59.88 for a family that stays all 12 months, but monthly families tend to leave sooner.)

**1/day vs 5/day: the trade-off in one line.** Revenue ≈ sign-ups × conversion. If 1/day costs you 30% of sign-ups, conversion has to rise by more than 1 ÷ 0.7 = **1.43×** (e.g. 2% → 2.9%) just to break even. 5/day almost never runs out for one child (1 sheet is a normal day), so it gives little reason to pay. Extra kids, answer keys and 20/30-problem sheets are the other reasons to pay.

**Option A: 1/day (built, recommended)** vs **B: 5/week**. A is simple to explain ("one sheet a day") and builds a daily habit, and it's already built and tested. B lets a child binge 5 on Monday and then hit a wall for 6 days, which feels worse and needs a weekly window.

**What would prove me wrong after 2 weeks** (count from the database; there is no analytics, by promise):
- Sign-ups per week fall more than ~30% compared with the 2 weeks before, with no rise in upgrades → go to `FREE_WORKSHEETS_PER_DAY=2` (one Render setting, no code).
- Fewer than ~20% of free families ever hit the limit → the limit isn't your lever; extra kids and answer keys are.
- Note: **conversion can't be measured until payments are switched on.**

---

## 5. Contradictions between the prompt and the repo: not built, your call

1. **Family CA$59.99 for 3 kids** vs **Premium CA$39.99 for 5 kids** already in the repo. A pricier plan with fewer kids makes no sense. Premium already beats SplashLearn's family plan (US$149/yr for 3). Recommend: no separate Family tier.
2. **Founding offer:** the repo has a Stripe coupon (first 100 families, **CA$29.99/yr, locked in forever**). The prompt says **CA$79 lifetime**. CA$79 ≈ 2 years of CA$39.99, after which those families pay nothing while still costing hosting. Recommend: keep the repo's coupon.
3. **Teachers "1 class, assign sets"** vs the repo's privacy design (teachers print only, **no student data**). I didn't build classes. Classroom billing (CA$99–149/class vs IXL US$349 for 25) would need this decision first.

---

## 6. The new name

Checks done Dec 15, 2026. Domains were looked up only, not bought.

| Name | App Store / Google Play | CIPO (Canada) | .com / .ca | Risk |
|---|---|---|---|---|
| **Prairie Sums** ✅ chosen | none / none | 0 results | free / free | low |
| Math Prairie | none / none | 0 | free / free | low |
| Pencil Prairie | none / none | 2 fuzzy, unrelated (La Prairie cosmetics, a design mark) | free / free | low |
| Twelve Sums | none / none | 0 | free / free | low (but Premium also has 20/30-problem sheets) |
| Prairie Practice | none / none | 1 fuzzy, unrelated | free / free | low |
| Little Steps Math | none / none | "Little Steps" has 14 marks, incl. "Little Steps Dance" (class 41, education) | free / free | medium |
| Prairie Math | none / none | not searched exactly | **taken** / free | medium |

Rejected:
- **MathSprout / Sprout Math:** App Store "MathSprout: Math Tutor" (SEDX), and on Google Play "Math Sprout: K–2 Math", "MathSprout: Math Worksheets" and "Sprout Math".
- **Maple Sums** and **North Star Math:** both domains taken.
- **Math Meadow, Maple Math, Chickadee Math, Sumwise, Sum Trail, Sumling:** existing apps.
- **Little Steps:** dozens of apps.
- **Sask Math Practice:** too narrow for US families and K–8.

These are store and register lookups, **not legal advice or a trademark clearance**. Ask a Canadian trademark agent before you spend on branding, and consider filing for "Prairie Sums" (class 41 and/or 9).

**Your steps to finish the rename** (the code is done):
1. Register **prairiesums.ca** (and .com) yourself.
2. In Render, set `SITE_URL`, `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`, and add the custom domain.
3. Email: set `DEFAULT_FROM_EMAIL` and `SUPPORT_EMAIL`, plus SPF/DKIM/DMARC from your email provider. There's no provider yet; the README suggests Postmark/Resend/SES.
4. Replace the `(TODO: real address)` contact addresses in `frontend/src/content/legal.js` and `strings.js`.
5. Stripe: rename the products to "Prairie Sums Premium – Monthly/Yearly" and set the public business name and statement descriptor.
6. Optional: rename the GitHub repo (GitHub redirects the old URL) and the Render service's display name. **Do not** rename the ids in `render.yaml`: a new id creates a new, empty database.
7. Google Search Console: add the new domain and submit `/sitemap.xml`.

Internal ids that intentionally keep the old name: the `render.yaml` resource ids, the visitor-token signing salt, the `ms.` browser-storage prefix, and the default `mathsprout-evyz.onrender.com` host until your domain is set.

---

## 7. What you decide

1. Free limit 1/day: keep it? (one setting to change)
2. Bundle prices: sell one-time (CA$9.99 / CA$14.99) or Premium-only? Times Tables stays the free sample. One-time sales still need a checkout built.
3. Render: **upgrade the DB before Dec 29**; Starter web, yes or no.
4. The three contradictions in section 5.
5. Check in your own browser after deploying: Print (a real printer), a phone, logged-in parent and child, and `/api/version` showing the new commit.

## How to get the code
Fix GitHub access first (connect or reconnect GitHub at claude.ai/connect-github; install the Claude GitHub App on the repo), and I can push the branch. Or apply it yourself from a clone of the repo:
```
git fetch /path/to/prairie-sums.bundle prairie-sums:prairie-sums
git push -u origin prairie-sums      # then open a PR into main
```
After merging, Render: Manual Deploy → "Deploy latest commit", then open `/api/version`. It should show the merged commit.
