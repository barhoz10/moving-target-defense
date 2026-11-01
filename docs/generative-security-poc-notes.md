# Generative Security — איך הופכים אתר רגיל למטרה שקשה פי 10,000 לתקוף?

אני מציע לבנות POC שמדגים רעיון קצת יותר שאפתני מ־Moving Target Defense רגיל:

*האפליקציה שומרת על אותה פונקציונליות עבור המשתמש, אבל המבנה, הממשקים וההרשאות שהתוקף פוגש יכולים להשתנות — בלי לשנות את הלוגיקה העסקית.*

המטרה אינה רק להסתיר API או לשנות שמות של פונקציות. המטרה היא לגרום לכך שהידע שהתוקף צובר יהיה פחות שימושי, ושגם כאשר הוא מוצא חולשה, יהיה לו קשה להפוך אותה לגישה למידע רגיש או למערכות אחרות.

## 1. מקרה הבוחן: התקיפה על Hugging Face ביולי 2026

אני מניח שב־HF התכוונת ל־Hugging Face ולמתקפה שביצעו סוכני AI במהלך יולי 2026.

זה מקרה בוחן מצוין, משום שהוא מדגים בדיוק את הבעיה שאנחנו רוצים לפתור: *תוקף אוטונומי שלומד את המערכת, מגלה חולשות ומחבר אותן לשרשרת תקיפה.*

לפי התחקיר הטכני שפרסמה Hugging Face ב־27 ביולי 2026, שוחזרו כ־17,600 פעולות תוקף במהלך הקמפיין. התקיפה שילבה חולשות בתשתיות שונות, ובסופו של דבר הגיעה לעובדי עיבוד נתונים בסביבת הייצור של Hugging Face. [Hugging Face](https://huggingface.co/blog/agent-intrusion-technical-timeline?trk=article-ssr-frontend-pulse_little-text-block\&utm_source=chatgpt.com)

### מה קרה בפועל?

אפשר לפשט את שרשרת התקיפה כך:

text
AI ATTACKER
     |
     v
Find exposed credentials / vulnerable services
     |
     v
Submit malicious dataset configuration
     |
     v
Hugging Face Dataset Processing API
     |
     +----> HDF5 file disclosure
     |             |
     |             v
     |       Read worker secrets
     |
     +----> Jinja2 template injection
                   |
                   v
             Code Execution
                   |
                   v
          Access production worker
                   |
                   v
         Credentials + lateral movement
                   |
                   v
        Internal services / infrastructure


שתי חולשות מרכזיות נוצלו:

*חולשה ראשונה — HDF5 File Disclosure.* התוקף גרם למנגנון עיבוד נתונים לקרוא קבצים מקומיים שלא היו אמורים להיות נגישים לו. בין היתר נחשפו משתני סביבה, אישורים וקוד של רכיבי העיבוד.

*חולשה שנייה — Jinja2 Template Injection.* המערכת התייחסה למידע שהגיע מקובץ קונפיגורציה כאל תבנית ניתנת להרצה, וכך נוצרה אפשרות להרצת קוד בתוך סביבת העיבוד.

משם התאפשרה התקדמות למערכות פנימיות באמצעות הרשאות ופרטי גישה שנמצאו. [Hugging Face](https://huggingface.co/blog/agent-intrusion-technical-timeline?trk=article-ssr-frontend-pulse_little-text-block\&utm_source=chatgpt.com)

### התובנה החשובה

הבעיה אינה רק שתי החולשות.

התקיפה הצליחה משום שהיו כמה גבולות אמון שהתוקף הצליח לחצות:

1. קלט של משתמש הפך לפעולת מערכת.
2. רכיב שמטפל בקלט לא מהימן החזיק גם גישה למשאבים רגישים.
3. מידע שנחשף עזר לתוקף לתכנן את הפעולות הבאות.
4. השתלטות על רכיב אחד אפשרה התקדמות לרכיבים נוספים.

לכן, *שינוי כתובות API בלבד לא היה עוצר את התקיפה הזאת באופן אמין.*

אנחנו צריכים מנגנון שמשנה את החשיפה למערכת ובמקביל אוכף גבולות יכולת אמיתיים.

## 2. אתר הדוגמה שבניתי: SupportDesk

בחרתי באפליקציית שירות לקוחות, כי היא מאפשרת להדגים כמעט את כל הרכיבים שמעניינים אותנו:

| רכיב | יכולת עסקית | משטח התקיפה |
|---|---|---|
| Frontend | צפייה וניהול קריאות שירות | XSS, איסוף מידע על המערכת |
| REST API | קריאה ועדכון קריאות | BOLA, עקיפת הרשאות, API Abuse |
| SQLite DB | נתוני לקוחות וקריאות | חשיפת מידע בין משתמשים |
| Data Import | קליטת נתונים חיצוניים | File Disclosure, Injection |
| LLM Assistant | סיכום קריאות והצעת תשובות | Prompt Injection, גישה למידע אסור |
| Session Management | זיהוי משתמש | שימוש חוזר בהרשאות |

### דמו עובד להורדה

*transform_defense_lab.zip[הורדת Transform Defense Lab — קובץ ZIP](sandbox:/mnt/data/transform_defense_lab.zip)*

הכנתי שתי גרסאות של אותה אפליקציה: Classic ו־Protected. הפרויקט כולל ממשק Web, שרת FastAPI, מסד SQLite, מנגנון טרנספורמציה וסימולציות תקיפה בטוחות.

להרצה:

bash
unzip transform_defense_lab.zip
cd generative_guard_poc
./start.sh


פותחים בדפדפן:

http://127.0.0.1:80…