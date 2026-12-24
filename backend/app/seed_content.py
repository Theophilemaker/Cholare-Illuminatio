"""First text for the website. Everything here can be changed in the dashboard.
No choir history, member or event is invented: those pages wait for real information."""

D = "@choraleilluminatio.rw"
STAFF = [  # name shown, sign-in email, roles, voice that they lead
    ("Admin", "admin" + D, ["admin"], None),
    ("President", "president" + D, ["president"], None),
    ("Vice President", "vicepresident" + D, ["vice_president"], None),
    ("Maestro", "maestro" + D, ["maestro"], None),
    ("Secretary", "secretary" + D, ["secretary"], None),
    ("Treasurer", "treasurer" + D, ["treasurer"], None),
    ("Member Follow-up", "followup" + D, ["member_followup"], None),
    ("Alumni Coordinator", "alumni" + D, ["alumni_coordinator"], None),
    ("Soprano Vocal Leader", "soprano" + D, ["vocal_leader"], "Soprano"),
    ("Alto Vocal Leader", "alto" + D, ["vocal_leader"], "Alto"),
    ("Tenor Vocal Leader", "tenor" + D, ["vocal_leader"], "Tenor"),
    ("Bass Vocal Leader", "bass" + D, ["vocal_leader"], "Bass"),
]

SECTIONS = [
    ("Soprano", "The highest voices of the choir. Sopranos often carry the melody."),
    ("Alto", "The warm lower women's voices that give the harmony its colour."),
    ("Tenor", "The higher men's voices that bring brightness and energy."),
    ("Bass", "The deep foundation on which every chord rests."),
]

SLIDES = [
    dict(eyebrow="Welcome to", title="Chorale Illuminatio", subtitle="Cantabo Domino in vita mea",
         caption="A vibrant choir community that sings in faith, grows in musical excellence, and serves with love.",
         primary_label="Explore Our Choir", primary_url="/about/our-story", secondary_label="Join Our Community", secondary_url="/join",
         fallback_image="/brand/login.webp", focal_x=30, focal_y=30, overlay=80),
    dict(eyebrow="Together in Song", title="Closer to God", subtitle="Four voices, one harmony",
         caption="Soprano, Alto, Tenor and Bass meet to rehearse, pray and serve the Church through music.",
         primary_label="Meet the Families", primary_url="/our-choir/families", secondary_label="See Our Events", secondary_url="/activities/events",
         fallback_image="/brand/hero-cross.webp", focal_x=60, focal_y=35, overlay=80),
    dict(eyebrow="Sing in Faith", title="Grow Together", subtitle="Serve with love",
         caption="Students, graduates and friends of the choir are welcome. There is a place for your voice.",
         primary_label="Join Our Choir", primary_url="/join", secondary_label="Ask a Question", secondary_url="/contact",
         fallback_image="/brand/register.webp", focal_x=35, focal_y=30, overlay=80),
]

W = "\n\n*The choir's leadership will publish the full text here.*"
PAGES = [
    ("about/our-story", "Our Story", "Who we are and why we sing",
     "Chorale Illuminatio is a choir that sings in faith, grows in musical excellence and serves with love.\n\nOur members are mainly students of the University of Rwanda and "
     "Rwanda Polytechnic, together with graduates and other friends who share our love of sacred music.\n\n## How we live as a choir\n\nIn music we are four voices: Soprano, Alto, Tenor and Bass. Each voice has its own leader.\n\n"
     "In daily life we are mixed families. A family brings together members of every voice, so that nobody stays alone and all support one another."),
    ("about/mission-and-vision", "Mission and Vision", "What guides us", ""),
    ("about/history", "Choir History", "Milestones on our journey", "Our verified history is being prepared." + W),
    ("about/motto-and-values", "Motto and Values", "Cantabo Domino in vita mea",
     "## Our motto\n\n**Cantabo Domino in vita mea** means *I will sing to the Lord all my life*. The words come from Psalm 104 (103 in the Latin Bible).\n\n## Our slogan\n\nSing in Faith. Grow Together. Serve with Love."),
    ("our-choir/leadership", "Choir Leadership", "The people who serve the choir", ""),
    ("our-choir/voices", "Vocal Sections", "Four voices, one harmony", ""),
    ("our-choir/families", "Choir Families", "Different voices, one home", ""),
    ("our-choir/membership", "Membership", "Who can join and how it works",
     "Membership is mainly for students of the University of Rwanda and Rwanda Polytechnic. Graduates and other friends of the choir can also apply.\n\n## How to join\n\n"
     "1. Create an account with your name, email and phone number.\n2. Confirm your email address.\n3. Sign in and complete your profile.\n4. A choir leader reviews your request.\n"
     "5. After approval you receive a member number, your voice and your choir family."),
    ("activities/rehearsals", "Rehearsals", "Open rehearsal times", ""),
    ("activities/events", "Events", "What is coming up", ""),
    ("activities/performances", "Concerts and Performances", "Hear us sing", ""),
    ("activities/calendar", "Choir Calendar", "All public activities by month", ""),
    ("music/repertoire", "Song Repertoire", "Songs that we sing", ""),
    ("music/library", "Music Library", "Recordings and materials",
     "Sheet music and practice recordings are for approved members, in line with the rights of composers and publishers. Members find them under **Music learning** in their dashboard."),
    ("music/learning", "Music Learning Resources", "First steps for every singer",
     "## Before you sing\n\n- Stand tall, with relaxed shoulders and knees.\n- Breathe low and quietly, so that your ribs open to the sides.\n- Warm up for five minutes with gentle humming and lip trills.\n\n"
     "## Reading the page\n\n- The **treble clef** marks the G above middle C. Sopranos and altos read from it.\n- The **bass clef** marks the F below middle C.\n- Tenors usually read a treble clef and sing one octave lower.\n\n"
     "## Practise well\n\nShort daily practice helps more than one long session. Learn the rhythm first, then the notes, then the words."),
    ("music/development", "Musical Development", "How we grow as musicians",
     "Members grow through regular rehearsals, work in their own voice and guidance from the Maestro. In their dashboard they find lessons, a practice planner, quizzes and feedback from the Maestro."),
    ("media/gallery", "Photo Gallery", "Moments of song and service", ""),
    ("media/videos", "Videos", "Watch and listen", ""),
    ("news", "News & Updates", "The latest from the choir", ""),
    ("news/announcements", "Announcements", "Important information", ""),
    ("news/achievements", "Achievements", "What we have accomplished together", ""),
    ("alumni", "Alumni Portal", "Once Illuminatio, always family",
     "Former members remain part of the choir. Register to receive news of reunions, share your story, or offer guidance to today's members.\n\nThe directory shows only people who agreed to be listed. We never show emails or phone numbers."),
    ("alumni/directory", "Alumni Directory", "Members who agreed to be listed", ""),
    ("alumni/stories", "Alumni Stories & Achievements", "Where the song has taken them", ""),
    ("alumni/events", "Alumni Events & Reunions", "Meet again", ""),
    ("alumni/mentorship", "Alumni Mentorship", "Share what you have learned",
     "Alumni can guide current members in studies, careers and music. To offer mentorship, register below and tick **I am willing to mentor**. The alumni coordinator connects people by hand and protects everyone's contact details."),
    ("alumni/give-back", "Give Back to Chorale", "Support the choir",
     "You can support the choir with time, skills, instruments, uniforms, transport or funds.\n\nOnline payments are not available on this website. Please send us a message, and the alumni coordinator will answer you personally. Never send money to anyone who contacts you in private."),
    ("alumni/register", "Alumni Registration", "Join the directory or update your details", ""),
    ("alumni/contact", "Contact the Alumni Coordinator", "We are glad to hear from you", ""),
    ("contact", "Contact Us", "Ask a question, invite us to sing, or say hello", ""),
    ("faq", "Frequently Asked Questions", "Quick answers", ""),
    ("help", "Help Centre", "Using CIMS",
     "## I did not receive the confirmation email\n\nLook in the spam folder. On the sign-in page, enter your email and password, then choose **Send the link again**.\n\n## I forgot my password\n\nChoose **Forgot password** on the sign-in page.\n\n"
     "## How do I install the app?\n\nUse the **Install App** button at the bottom of every page. On iPhone and iPad, open the site in Safari, tap **Share**, then **Add to Home Screen**.\n\n## Still need help?\n\nSend us a message from the Contact page."),
    ("privacy", "Privacy Policy", "How we care for your information",
     "**Draft for review by the choir's leadership before launch.**\n\n## What we collect\n\nYour name, email and phone number when you register. After you sign in you can add profile details such as your birthday, studies and voice.\n\n"
     "## How we use it\n\nWe use it to manage membership, activities and communication. We do not sell it.\n\n## Your birthday\n\nIt is private until you choose otherwise. Your birth year is never shown unless you allow it.\n\n"
     "## AI features\n\nQuestions sent to the assistant may be processed by an outside AI service. Do not write private information there. We keep usage counts, not the text.\n\n## Cookies\n\nWe use one secure cookie to keep you signed in, and small preferences for language and theme.\n\n"
     "## Your choices\n\nYou can see and correct your details in your profile. To receive a copy or ask for deletion, contact us."),
    ("terms", "Terms and Conditions", "Rules for using CIMS",
     "**Draft for review by the choir's leadership before launch.**\n\n- Give correct information and keep your password to yourself.\n- An account is not yet a membership. A choir leader approves each request.\n- Respect other members, and the rights of composers and publishers.\n"
     "- Accounts that break these rules can be suspended."),
]

FAQS = [
    ("Who can join Chorale Illuminatio?", "Students of the University of Rwanda and Rwanda Polytechnic, graduates, and other friends of the choir can apply. A choir leader reviews every request."),
    ("How do I join the choir?", "Choose Join Our Choir, create an account, confirm your email address and complete your profile. You will be told when a leader has made a decision."),
    ("Do I need to read music?", "Tell us about your experience in your profile. Reading music helps, and our learning page is a good first step."),
    ("Which voice will I sing?", "The Director of Music places each member in Soprano, Alto, Tenor or Bass. The choir also has mixed families, where members of every voice support one another."),
    ("Can I sign in with Google or Microsoft?", "Yes, when those buttons are active on the sign-in page. A choir leader still approves your membership."),
    ("How do I invite the choir to sing at an event?", "Send a message from the Contact page with the date, place and kind of event."),
    ("I am a former member. How do I stay connected?", "Open the Alumni Portal and choose Alumni Registration."),
    ("How do I install the CIMS app?", "Use the Install App button at the bottom of the page. On iPhone and iPad, use Share and then Add to Home Screen in Safari."),
]

GREETINGS = [
    ("spiritual", "Happy birthday, {name}! Chorale Illuminatio celebrates you today. May your new year be filled with God's blessings, joy, love and beautiful songs."),
    ("friendly", "Happy birthday, {name}! Our harmony is richer because you are in it. Enjoy your day!"),
    ("formal", "Dear {name}, on behalf of Chorale Illuminatio we wish you a happy birthday, good health and continued growth in song and service."),
    ("short", "Happy birthday, {name}! May the Lord keep a song in your heart."),
]

FINANCE_CATEGORIES = {
    "income": ["Member contributions", "Donations", "Concerts and events", "Other income"],
    "expense": ["Transport", "Uniforms", "Instruments and equipment", "Concerts and events", "Communication", "Welfare", "Other expenses"],
}
