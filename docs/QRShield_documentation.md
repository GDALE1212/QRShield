# QRShield Documentation

**Plain-language guide for presentation**

QRShield helps a person check a QR code before opening the link inside it. A QR code can look harmless, but it may hide a website address. QRShield reads the QR code, checks the web address for warning signs, and shows a simple result: **Low**, **Medium**, or **High** risk.

This guide explains what QRShield does, why it does it, the rules it uses, and the results observed in a local test run. It avoids implementation detail; the technical version is in [backend documentation](backend.md).

---

## 1. What QRShield does

A user uploads a QR image or points a camera at one. QRShield then:

1. **Finds the QR code** in the image.
2. **Reads the hidden content**, usually a web address.
3. **Checks the address** against a list of safety rules.
4. **Gives a risk score and color** so the user can decide whether to open it.
5. **Explains the reason** by listing the warning signs found.

QRShield does **not** open the website. It does not run the page, download it, or test it with a live threat database. It only examines the address text that was encoded in the QR code.

---

## 2. Example: if this URL is decoded, this is the result

| Decoded QR content | What QRShield noticed | Result shown |
| --- | --- | --- |
| `https://example.com` | No warning signs | **Low**, score **0** — “No known threat detected” |
| `https://example.com/verify?user=test` | The word `verify` is a common phishing-style word | **Medium**, score **25** — “Suspicious” |
| `https://example.com/login?next=verify` | The words `login` and `verify` appear | **Medium**, score **25** — “Suspicious” |
| `http://192.168.1.10/verify` | Uses an IP address, contains `verify`, and is not encrypted | **High**, score **75** — “Potentially malicious” |
| `https://bit.ly/abc123` | Uses a known link shortener that hides the final destination | **Medium**, score **25** — “Suspicious” |
| `QRShield offline payload` | The content is plain text, not a web address | No URL risk analysis; QRShield shows the text only |
| `not a url` | The content is not a valid web address | No URL risk analysis; user is told to verify the QR source |

These examples are from the built-in rule set and recorded checks. They are explanations of warning signs, not proof that a site is safe or malicious.

---

## 3. What the result screen shows

When a QR code is scanned successfully, the result panel shows:

| Item | Meaning |
| --- | --- |
| **Decoded content** | The text or web address hidden inside the QR code |
| **Risk level** | Low, Medium, High, or Inconclusive |
| **Risk score** | A number from 0 to 100 based on warning signs |
| **Findings** | The list of rules that triggered, with a short explanation |
| **Recommendation** | Plain-language advice on what to do next |
| **Decoder information** | Which QR reader and image improvement method worked, when available |

If the QR code cannot be read, QRShield says so. It does not invent a link or a risk score.

---

## 4. How the risk score works

QRShield uses a weighted rule system. Each rule is worth a certain number of points. If several rules apply, their points are added together. The maximum score is **100**.

The same rule is counted only once, even if it matches several times. For example, a URL with `verify` repeated many times still receives one `suspicious_keywords` finding.

### Risk bands

| Score | Risk level | Meaning | Suggested action |
| --- | --- | --- | --- |
| **0–24** | Low | No significant warning signs were found | You may open the link, but verify the source before entering sensitive information |
| **25–49** | Medium | Some warning signs were found | Inspect carefully; do not enter credentials or payment details unless you trust the source |
| **50–100** | High | Several strong warning signs were found | Do not open the link or provide sensitive information; verify through a trusted channel first |
| Invalid input | Inconclusive | The address could not be analyzed | Verify the QR source before opening any link |

HTTPS alone does not make a link safe. HTTP alone is only a small warning. A high score usually comes from several signals together.

---

## 5. Rules, severity, description, and scoring

“Severity” describes how serious a single warning sign is. “Score” is how many points that warning adds to the total risk score.

| Rule | Severity | Description | Score |
| --- | --- | --- | ---: |
| Excessive URL length | Low | The URL is unusually long | 10 |
| IP-based URL | High | The URL uses an IP address instead of a domain name | 45 |
| Suspicious keywords | Medium | The URL contains potentially suspicious words | 25 |
| Excessive subdomains | Medium | The web address has an unusually large number of parts | 25 |
| Embedded credentials | High | The URL contains a username or password inside it | 45 |
| Excessive encoding | Medium | The URL contains many encoded characters | 15 |
| Unencrypted connection | Low | The URL uses HTTP; the connection is not encrypted | 5 |
| Known URL shortener | Medium | The URL uses a known link-shortening service, which hides the final destination | 25 |
| Suspicious TLD | Medium | The URL uses an ending that is common in abusive URLs | 25 |
| Suspicious domain structure | Medium | The domain name has unusual hyphens or encoded parts | 25 |
| Misleading URL structure | Medium | The URL path or query contains another URL-like destination | 25 |
| Double encoding | Medium | Some characters were encoded twice | 20 |

Examples of suspicious keywords include `login`, `verify`, `account`, `password`, `banking`, `secure`, `update`, `signin`, `wallet`, `payment`, `confirm`, `invoice`, `auth`, `claim`, and `bonus`. These words are not malicious by themselves; they are common in fake login and payment pages, so they add a caution signal.

The shortener list and suspicious-ending list are local lists. They are not a live security feed.

---

## 6. Computer vision algorithms and how they help

QRShield uses image-processing methods to improve the chance of reading a QR code. It tries the simplest version first and stops as soon as the QR code is read.

| Algorithm or tool | Plain-language description | How it helps |
| --- | --- | --- |
| Original image | QRShield first tries the image exactly as uploaded | Many QR codes are already clear, so no change is needed |
| CLAHE | Makes dark and light areas easier to tell apart | Helps when lighting is uneven or the QR code is faded |
| Gaussian blur | Smooths tiny visual noise | Helps when the image is grainy or slightly blurry |
| Otsu thresholding | Converts the image into clear black-and-white areas | Helps separate the QR pattern from its background |
| OpenCV QR detector | Finds the QR square and reads the pattern | Main QR-reading method |
| ZXing-C++ fallback | A second QR reader | Used when the first reader finds a QR code but cannot decode it, or as a final attempt |
| Candidate order | Tries original, then CLAHE, then blur, then black-and-white | Avoids unnecessary work and keeps the result traceable |

OpenCV and ZXing-C++ are third-party QR-reading libraries. The risk rules and scoring are QRShield's own logic. QRShield does **not** use machine learning or deep learning.

---

## 7. Results from the recorded local run

The following results came from a real local run on **2026-11-23** using controlled sample QR images. They show what the system actually returned. They are **not** a detection-rate study or a guarantee for all real-world photos.

| QR sample type | QR found? | Content read? | Reader used | Risk result |
| --- | --- | --- | --- | --- |
| Clean | Yes | Yes | ZXing-C++ fallback | Medium, score 25 |
| Distorted | Yes | Yes | ZXing-C++ fallback | Medium, score 25 |
| Blurred | Yes | Yes | ZXing-C++ fallback | Medium, score 25 |
| Occluded / partly covered | Yes | No | None | No analysis |
| Low light | Yes | Yes | ZXing-C++ fallback | Medium, score 25 |
| Real-world style sample | Yes | Yes | ZXing-C++ fallback | Medium, score 25 |
| Unreadable noise image | No | No | None | No analysis |

All successfully decoded sample URLs contained the word `verify`, which is why the result was **Medium, score 25**.

In this run, the first reader detected several QR codes but could not decode them, so the second reader completed the decode. The contrast, blur, and black-and-white candidates were attempted on difficult samples, but none produced a successful decode in that run. No improvement claim is made.

---

## 8. Why the design is useful

- **Clear decision support:** The user sees a color and score instead of only a raw address.
- **Explainability:** Each warning sign is listed with a plain-language reason.
- **Conservative behavior:** If the QR code cannot be read or the address is invalid, QRShield does not guess.
- **No hidden internet check:** The link is not opened by the system.
- **Readable process:** The result can show which image method and QR reader succeeded.

---

## 9. Limitations to mention in a presentation

- QRShield checks **address patterns**, not the actual website content.
- A legitimate site can contain words like `login` or `verify` and may be marked Medium.
- A malicious site on a normal-looking domain may not trigger any rule.
- The shortener and suspicious-ending lists are fixed lists, not live intelligence.
- Scores are starting values that should be tuned with real usage data.
- The app is intended for local or trusted use; it has no accounts, database, or rate limiting.
- No machine learning is used, and no detection-rate claims should be presented.

---

## 10. Simple presentation flow

1. **Problem:** A QR code can hide a dangerous link.
2. **Solution:** QRShield reads the QR code and checks the address before the user opens it.
3. **How reading works:** Try the original image, then improve contrast, reduce noise, or simplify to black and white; use a second QR reader when needed.
4. **How checking works:** Add points for warning signs such as IP addresses, risky words, shorteners, credentials, or unusual structure.
5. **Example:** `https://example.com/verify?user=test` → one Medium keyword rule → score 25 → “Suspicious.”
6. **Result:** Show risk color, score, reasons, and recommendation.
7. **Honest limits:** It is a helper, not a guarantee; it never opens the link.

For technical setup, API details, and configuration, see [backend documentation](backend.md), [frontend documentation](frontend.md), and [testing/admin guide](testing.md).
