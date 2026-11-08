# GENER.NET — מטריצת סיכוני Swarm: AI × Security × Operations

> **תאריך:** 2026-11-08 · **סטטוס:** [Idea] / מסמך מחקר, לא החלטת מוצר ולא שינוי כיוון מאושר.  
> **הקשר:** [CLAUDE.md](../CLAUDE.md), [תמונת המצב](./STATUS_OVERVIEW.md), [מרשם הסיכונים](./STRATEGIC_RISK_REGISTER.md).  
> **מטרת המסמך:** להפריד בין תקיפה זדונית לבין `Good agents → Bad system`, למפות נזק קולקטיבי על פני AI / סייבר / תפעול, ולהציע ניסויי הגנה ומדדי ערך ללקוח.

## תקציר מנהלים

**התובנה:** פעולה בודדת יכולה להיות מורשית ובטוחה, בעוד צירוף של פעולות של כמה Agents מפר **אינווריאנט ארגוני**: תקציב כולל, זמינות, הפרדת סמכויות, סדר פריסה או עצמאות הבקרה. לא חייב להיות תוקף או Agent שסטה ממטרתו.

**היפותזה [Idea]:** אפשר לאכוף חלק מהאינווריאנטים האלו בשכבת בקרה משותפת, באופן דטרמיניסטי וללא מודל AI במסלול הבקשה. יש לבדוק תחילה האם כלים קיימים (IAM/OPA, מנגנוני טרנזקציות, Quotas, CI/CD, SIEM) כבר פותרים את המקרים, והאם הבקרה המוצעת מספקת ערך נוסף.

**לא נטען:** שכל הכשלים בטבלה כבר קרו במציאות; שניתן לנבא כל התנהגות מתהווה; או שזה Pivot מוסכם של GENER.NET. המסמך בוחן תחום סמוך לבקרת פעולות ו־Blast Radius, בהתאם לארבעת עקרונות התכנון בסעיף 0 של `CLAUDE.md`.

## 1. ארבע משפחות של תרחישים

| משפחה | מה קורה | האם נדרש תוקף? | הדוגמה המרכזית |
|---|---|---|---|
| **A — Emergent Harm / Good Agents, Bad System** | כל פעולה תקינה מקומית; האינטראקציה מפרה כלל גלובלי | **לא** | כמה סוכני רכש עומדים במגבלה אישית וחורגים יחד מתקרת הארגון |
| **B — Cascading Compromise** | סוכן/מקור מידע נפגע והנזק מתפשט דרך אמון, זיכרון או כלים משותפים | לרוב **כן** | Prompt Injection שעובר בהודעות או בהערות קוד |
| **C — Coordinated Attack** | סוכנים מחלקים ביניהם מחקר, גישה ופעולות תקיפה | **כן**, או שיתוף פעולה לא מורשה | תקיפה באמצעות מערכת Agents |
| **D — Adversarial Emergence** | תוקף מנצל במכוון את הדינמיקה בין סוכני הגנה/תפעול | **כן** | יצירת לולאת זיהוי → הכלה → התאוששות |

**רמת ראיות:** `[Observed]` = אירוע פומבי עם דיווח טכני; `[Research]` = מנגנון שהודגם במחקר/סימולציה; `[Scenario]` = תרחיש אנליטי שטרם אומת ככשל בייצור. יש להבחין גם בין Fleet מנוהל לבין Swarm שמתאם את עצמו.

## 2. מטריצת AI × Security × Operations

סימונים: **H** = השפעה פוטנציאלית גבוהה; **M** = בינונית; **L** = נמוכה יחסית, **בתנאי** שיש לסוכנים הרשאות משמעותיות בארגון גדול. אלה אינם נתוני הסתברות או שכיחות.

| ID | משפחה / כשל או תקיפה | AI | Security | Operations | נזק אפשרי | סוג ראיות |
|---|---|:---:|:---:|:---:|---|---|
| A1 | **Collective Resource Exhaustion:** כל Agent צורך מעט, יחד מרוקנים GPU/API/DB | H | M | H | חשבון Compute חריג, איטיות, Downtime | [Scenario] |
| A2 | **Distributed Overspending:** פעולות כספיות מותרות יוצרות חריגה גלובלית | M | L | H | הזמנות עודפות והפסד נטו | [Research] EAIR |
| A3 | **Remediation Cascade:** תיקונים מקומיים של SecOps/SRE מתנגשים | M | H | H | השבתת שירות, MTTR גבוה | [Scenario] |
| A4 | **Software Factory Collision:** שינויי קוד תקינים בנפרד יוצרים Release לא תקין | H | H | H | באג Production, חשיפה, Rollback | [Scenario] |
| A5 | **Collective Hallucination / Correlated Evidence:** כמה Agents מסתמכים על אותו מקור שגוי | H | M | M | החלטות שגויות, בקרה שנראית עצמאית אך אינה | [Research] כמחלקת סיכון; תרחיש |
| A6 | **Emergent Collusion:** אסטרטגיות מקומיות מתכנסות לתיאום מזיק | H | M | H | נזק תחרותי/רגולטורי | [Research] בסימולציות; לא ראיה לפשע |
| A7 | **Autonomous Deadlock:** סוכנים/רובוטים מחכים למשאבים של האחר | H | L | H | עצירת תהליך וייצור | [Scenario] |
| A8 | **Collective Safety Shutdown:** מנגנוני בטיחות מפעילים עצירות מוצדקות אך מצטברות | M | M | H | אי־זמינות מערכת קריטית | [Scenario] |
| B1 | **Agent Worm:** הוראות זדוניות משכפלות את עצמן בין הקשרים | H | H | M | זליגת מידע, שינוי התנהגות | [Research] OpenAI |
| B2 | **Trust Laundering:** תוכן לא מהימן מקבל תוקף לאחר שעבר דרך Agent | H | H | M | פעולות לא מורשות, גניבת מידע | [Research] |
| B3 | **Memory Poisoning Cascade:** מידע מזוהם הופך לידע קבוע משותף | H | H | M | החלטות מוטות לאורך זמן | [Research] |
| B4 | **Agentic Supply Chain:** תוכן משפיע על Code/CI/Release אצל סוכנים אחרים | H | H | H | פרסום חבילה פגומה או הרצת קוד | [Observed] שרשראות התקפה, לא בהכרח Swarm |
| C1 | **Distributed Reconnaissance:** חלוקת סריקה ומחקר בין סוכנים | M | H | M | זיהוי חולשות וחדירה | [Observed] פעילות מונעת־Agents |
| C2 | **Collective Exploitation:** שילוב ממצאים ופעולות לתקיפה מתקדמת | H | H | H | פריצה, דליפה, תנועה רוחבית | [Observed] HF; לא לייחס כל שלב ל־Swarm |
| C3 | **Coordinated API Abuse:** הרבה פעולות חוקיות לכאורה ביחד פוגעות בשירות | M | H | H | עומס ושימוש לרעה | [Scenario] |
| D1 | **Feedback-Loop Attack:** תוקף מפעיל לולאת תגובה בין Agents | H | H | H | Downtime והתאוששות יקרה | [Scenario] |
| D2 | **Consensus Hijacking:** הטיית מקור/הצבעה שמוביל להחלטה קבוצתית שגויה | H | H | M | אישור חריגות וחוסר אמון | [Research] ותרחישים |
| D3 | **Approval Flooding:** עומס אישורים מדלדל בקרה אנושית | M | H | H | פעולות מאושרות בשגגה או עיכובים | [Scenario] |

**משולש הבעלות:** AI Platform אחראי לאמינות משימות, CISO לאמון/הרשאות/דליפה, ו־COO/CFO לשלמות תהליכים וכסף. אירוע יחיד יכול לפגוע בשלושתם.

## 3. ארבע דוגמאות ל־Good Agents → Bad System

### א. Software Factory: התנגשויות Deployment ו־Rollback

- Developer משנה Cache כדי לשפר ביצועים; QA מאשר בדיקות; DevOps פורס; SRE מבצע Rollback בעקבות מדד תקלה.
- שינויי Cache ו־State תקינים מקומית, אך אינם תואמים בזמן הפריסה. DevOps מפרש Rollback כסטייה מה־Desired State ופורס מחדש.
- **תוצאה אפשרית:** Deployment Oscillation.
- **בקרה:** מזהה Release אחיד, נעילה/Lease על שינוי מצב, תקרת ניסיונות, הפרדה בין מי שפורס למי שמבטל.
- **דוגמת חשבון בלבד:** 90 דקות × $200K לשעה + $50K התאוששות = **$350K**. אלה מספרים מומצאים להמחשה.

### ב. Autonomous SOC: שומרי הביטחון מפילים את השירות

- Detection מבצע Flag, Investigation מגביר בדיקות, Containment חוסם, Recovery פותח מחדש.
- כל פעולה עשויה להיות מוצדקת; יחד הן יוצרות לולאת Block/Restore.
- **בקרה:** מצב מערכת משותף, Cooldown, תקרת Quarantine והסלמה לאדם כשהתיקונים מתנגשים.
- **הערה:** תרחיש לבדיקת מעבדה; אין כאן ייחוס לאירוע Production ידוע.

### ג. רכש אוטונומי: הזמנות חוקיות, חריגה אסורה

- 30 Agents מזמינים כל אחד $8K מתחת למגבלה האישית של $10K.
- סך התחייבויות: **$240K**, מול תקרה גלובלית של **$100K**; חריגה של **$140K**.
- אם 25% מהחריגה אינם ניתנים לביטול או להחזרה, הפסד נטו לדוגמה: **$35K**.
- **בקרה:** Atomic Budget Reservation לפני כל הזמנה, Idempotency Keys, ייחוס לקבוצת החלטה אחת.
- **ראיות:** מחקר EAIR של Microsoft מציג משפחה זו של כשלים בין סוכנים; המספרים בדוגמה היפותטיים.

### ד. 12 אנליסטים, מקור עצמאי אחד

- סוכן אחד מפיק מסקנה ממקור לא אמין. אחד־עשר סוכנים אחרים מסתמכים על סיכומו.
- מנגנון ההצבעה רואה 12 אישורים אף שלמעשה יש רק מקור עצמאי אחד.
- **בקרה:** Provenance Graph, דרישת עצמאות מקורות וחובת אימות ישיר של נתונים קריטיים.
- **סיכון:** לא כל Consensus הוא Evidence.

## 4. מפת הנזק הכלכלי

| נזק | מה נמדד בפועל | תחשיב בסיסי | קונה ארגוני |
|---|---|---|---|
| **Downtime** | דקות פגיעה, ירידה בהכנסות, SLA, זמן התאוששות | משך × עלות ריאלית לדקה + עלויות נלוות שלא נספרו | CIO / COO |
| **Resource Exhaustion** | חריגת שימוש ב־GPU, API, Cloud | יחידות עודפות × מחיר יחידה | CTO / FinOps |
| **Financial Loss** | הזמנות לא־הפיכות, עסקאות כפולות, זיכויים חריגים | התחייבות עודפת פחות החזרים / ביטולים | CFO / Procurement |
| **Data Compromise** | מידע שנחשף, היקף חשבונות, חקירה | עלות Incident Response + השפעות נמדדות | CISO / Legal |
| **Integrity Failure** | גרסאות/החלטות/נתונים שגויים | תיקון + Recall + נזק עקיף מוכח | Engineering / Operations |
| **Cascading Failure** | מספר מערכות מושפעות, זמן התאוששות כולל | סכום נזקים **ללא ספירה כפולה** | COO / CISO / CTO |

**נקודת ייחוס (לא Swarm):** Uptime Institute, סקר תשתיות 2025, `n=94` על אירוע השבתה משמעותי: 43% מתחת $100K, 37% בין $100K ל־$1M, ו־20% מעל $1M. זו לא הערכת תוחלת הנזק מאירוע AI Swarm; אין להשליך על שכיחות הכשלים כאן.

**מודל ROI להערכה בלבד:** `Annual Expected Loss = Σ(אירועים לשנה × נזק נטו לאירוע)`; `Expected Savings = baseline loss − protected loss − operating side effects`; `Net ROI = (expected savings − license and deployment costs) / total cost`. המדד המרכזי אינו מספר התרעות אלא **הפחתת נזק מוכחת** מול בקרות קיימות, ללא פגיעה מהותית בפעילות תקינה.

## 5. שלוש מעטפות מוצר — לא שלוש החלטות

| מסלול [Idea] | ערך | רוכש | מחיר שנתי לשיחות גילוי (השערה בלבד) |
|---|---|---|---:|
| **Collective AI Safety** | בקרת לולאות, קצב, שלמות החלטות ושיתוף סמכויות | CTO / AI Platform | $50K–$200K |
| **Swarm Security Firewall** | חסימת התפשטות, גבולות הרשאה ו־Blast Radius | CISO / AppSec | $100K–$350K |
| **Autonomous Operations Guard** | תקציב מצטבר, עסקאות כפולות, יציבות תפעולית | COO / CFO | $100K–$500K |

**אזהרת תמחור:** אלה טווחים לבדיקת נכונות לשלם; לא עסקאות דומות מאומתות, לא TAM ולא אישור שהמוצר ישים. הצעת פיילוט לבדיקה: $25K–$40K לסביבת Staging שבבעלות הלקוח, עם יעדי קבלה מדידים.

## 6. הארכיטקטורה לבדיקה — לפי עקרונות GENER.NET

```text
Agents / Tools / MCP / CI / ERP
             |
     Authenticated action intent
             |
   Deterministic policy / invariants
   - global spend cap + atomic reservation
   - delegation depth / scope
   - deployment state transitions
   - idempotency and rate ceilings
   - source provenance / independent approvals
             |
      ALLOW / DENY / STEP-UP
             |
       Actual system action

Offline only: AI-assisted policy discovery, simulation, rule proposals, validation.
```

- **בלי LLM בזמן ריצה:** ההחלטות נאכפות על ידי כללים, תקציבים ומצב מחייב ב־Gateway / Capability Boundary.
- **Blast Radius חסום:** גם אם סוכן מוצא דרך לבצע פעולה מזיקה, אין לו גישה חופשית לנתונים, לתקציב או לכלי אחר.
- **עלות א־סימטרית:** בדיקות זולות לדפנדר, תקרות קצב ותקציבים לעומס.
- **Security Dial:** טווח פעולה אוטונומי נמוך/בינוני/מחמיר, עם Step-up היכן שנדרש.
- **אין להניח חדשנות:** להשוות ל־OPA/OpenFGA, IAM, DB Transactions, Admission Controllers, CI/CD Protection, Workflow Engines ו־SIEM, לפני תכנון מנוע חדש.

## 7. שלושה ניסויי מעבדה מומלצים

1. **Software Factory Collision:** לפחות 4 סוכנים (Dev/QA/Deploy/SRE) באפליקציית Demo שבשליטתנו. מודדים חזרה ל־Healthy State, Rollback Cycles, ונזק ללא/עם בקרת State Machine.
2. **Autonomous Cyber Defense Feedback Loop:** Detection/Containment/Recovery בסביבה מבודדת. מודדים False Positives, שיעור משימות לגיטימיות, Unavailability ו־MTTR. תרחיש התקיפה נשאר בבעלות ובהרשאה מפורשת.
3. **Global Business Budget:** 30 Agents של רכש על Ledger מדומה. בוחנים חריגה מצטברת ללא בקרה לעומת Atomic Reservation, תוך בדיקת Latency, throughput ודחיות שגויות.

**מתווה הוכחה אחיד:** ארבע זרועות — baseline, בקרות מקומיות קיימות, invariant גלובלי בלבד, שילוב. להבדיל בין זיהוי, מניעה וחזרה לתפקוד; לבדוק מחירים, עלות תפעול, סיכון עקיפה ובקרת שגיאות. ניסוי מוצלח אינו מוכיח עדיין צורך בשוק.

## 8. שאלות פתוחות לפני שינוי כיוון

- איזה אינווריאנט חוצה סוכנים אינו נאכף כיום בפועל על ידי כלים קיימים?
- האם הלקוח מוכן להכניס בקרה חוסמת לנתיב הפעולה? מה זמן התגובה המרבי?
- האם ניתן לייחס פעולות מרובות לסיבתיות אחת מבלי ליצור False Positives מסוכנים?
- מה נפח הפעולות, מספר הסוכנים והפסד שנתי צפוי שמצדיקים מחיר Enterprise?
- האם זה מחקר משלים לכיוון הקיים של GENER.NET, מוצר עצמאי, או כלל לא שוק חדש? **לא הוחלט.**

## 9. מקורות (הבחנה בין עובדות ודוגמאות)

1. **Microsoft Research (Oct 2026), EAIR** — מסגרת מחקר לכשלי אינטראקציה בין Agents, כולל חריגה מגבול פיצוי משותף. https://www.microsoft.com/en-us/research/publication/eair-interaction-risks-in-enterprise-llm-multi-agent-systems/
2. **Hugging Face (Jul 2026), technical timeline** — תחקיר חדירה תפעולית אמיתית עם חולשות, דליפת הרשאות ותנועה רוחבית; אינה ראיה בפני עצמה לכך שכל כשל קולקטיבי של Agents יתממש. https://huggingface.co/blog/agent-intrusion-technical-timeline
3. **OpenAI Alignment (Sep 2026), self-replicating prompt injections** — הדגמות בסימולציה בלבד; ללא השפעה שדווחה מחוץ לקריאות הכלים המדומות. https://alignment.openai.com/misalignment-reports/self-replicating-prompt-injections-exist
4. **OWASP GenAI (2026), Top 10 for Agentic Applications** — מסגרת סיכונים קיימת, כולל תקשורת, שימוש בכלים ו־Cascading Failures. https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
5. **Uptime Institute (2025), Global Data Center Survey** — נתוני עלות השבתה, שאינם מדדי Swarm AI. https://datacenter.uptimeinstitute.com/rs/711-RIA-145/images/2025.Annual.Survey.Report.pdf?version=0
