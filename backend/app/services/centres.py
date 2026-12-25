"""The centres of version 17. One description for each kind of work: its fields, who leads it and who may see it.
The screens and the checks both read this file, so a new field needs only one line here."""

T, A, N, D, U = "text", "area", "number", "date", "url"


def f(key, label, type=T, *options, hint="", req=False, half=None, cols=(), private=False):
    return {"key": key, "label": label, "type": type, "options": list(options), "hint": hint, "required": req, "cols": list(cols),
            "half": type in (T, N, D, U, "select", "country") if half is None else half, "private": private}


RIGHTS = ("Not checked", "Free to share", "Permission given", "Only inside the choir")
LANGS = ("Kinyarwanda", "English", "French", "Kiswahili", "Latin", "Lingala", "Luganda", "Other")
VOICES = ("Soprano", "Alto", "Tenor", "Bass")
# The way of one song through the year. From READY on, the rights must be clear and a second leader must agree.
STAGES = ("Chosen", "Rehearsal", "Recording", "Editing", "Listening together", "Approved", "Published", "In the archive")
READY = STAGES[5:]

# make: who may start one. member = every member (a leader decides), lead = only leaders of the centre, guest = also visitors of the website
# see: who reads it when it is accepted. member | lead | own (only the person and the leaders of the centre) | people (only the people named in it, and the leaders)
CENTRES: dict[str, dict] = {
    "heritage": {"title": "African Sacred Music Heritage Centre", "about": "Songs, stories and documents of African sacred music, with their origin and their rights.", "need": "history.manage", "public": "/heritage", "browse": ["country", "tradition", "language", "composer"],
        "kinds": {"item": {"one": "Archive item", "many": "Archive items", "add": "Add to the archive", "make": "member", "see": "member", "public": True, "files": "Recordings, sheet music and documents", "fields": [
            f("type", "Type", "select", "Song", "Recording", "Photograph", "Interview", "Document", "Story", "Research", req=True), f("country", "Country of origin", "country", req=True), f("language", "Language", "select", *LANGS), f("tradition", "Musical tradition", hint="For example: Catholic liturgy, Gregorian, drums and dance"),
            f("composer", "Composer or traditional attribution"), f("arranger", "Arranger"), f("period", "Date or period, when known"), f("background", "Historical and cultural background", A), f("youtube", "Video or recording (YouTube link)", U),
            f("rights", "Copyright and permission", "select", *RIGHTS, req=True, hint="It can be public only when it is free to share or when the permission was given."), f("source", "Source", hint="Where do these facts come from?", req=True), f("verified", "Checked by", hint="Who confirmed the facts?")]}}},
    "network": {"title": "International Choir Network", "about": "Choirs and music organisations that work with us.", "need": "outreach.manage", "public": "/network", "map": True,
        "kinds": {"partner": {"one": "Partner choir", "many": "Partner choirs", "add": "Add a partner choir", "make": "lead", "see": "member", "public": True, "files": "Agreements and documents", "fields": [
                f("country", "Country", "country", req=True), f("city", "City"), f("tradition", "Musical tradition"), f("website", "Website", U), f("about", "Description", A), f("verified", "How was this choir checked?", hint="For example: a call with the director, or the official website", req=True), f("since", "Partner since", D),
                f("contact", "Contact person", private=True), f("email", "Email", private=True), f("phone", "Phone", private=True)]},
            "exchange": {"one": "International activity", "many": "International activities", "add": "Plan an activity", "make": "lead", "see": "member", "public": True, "dates": True, "people": "Participants", "parent": "partner", "fields": [
                f("type", "Type", "select", "Joint performance", "Cultural exchange", "Workshop", "Meeting", "Other"), f("country", "Country", "country"), f("place", "Place"), f("about", "Description", A), f("result", "Result", A)]},
            "request": {"one": "Collaboration request", "many": "Collaboration requests", "add": "Write down a request", "make": "guest", "see": "lead", "form": "Ask to work with our choir", "fields": [
                f("country", "Country", "country", req=True), f("city", "City"), f("person", "Your name", req=True), f("email", "Email", req=True), f("website", "Website", U), f("message", "What would you like to do together?", A, req=True)]}}},
    "rehearsal": {"title": "Virtual Rehearsal Studio", "about": "Meet in a rehearsal room on the screen: the four voices, the conductor, the beat and the recordings.", "need": "music.teach",
        "kinds": {"session": {"one": "Virtual rehearsal", "many": "Virtual rehearsals", "add": "Plan a virtual rehearsal", "make": "lead", "see": "member", "times": True, "parent": "room", "event": True, "song": True, "files": "Documents", "live": True, "fields": [
                f("about", "What do we practise?", A), f("order", "Plan of the rehearsal", "rows", cols=("Minutes", "What", "Voices")), f("bpm", "Tempo (beats in a minute)", N), f("call", "Link for speaking together (Google Meet or another service)", U, hint="The room shows and counts. For speaking, open a call beside it."), f("review", "What went well, and what do we improve?", A)]},
            "room": {"one": "Virtual room", "many": "Virtual rooms", "add": "Add a room", "make": "lead", "see": "member", "fields": [
                f("scene", "Look of the room", "select", "Church", "Rehearsal hall", "Open air", req=True), f("seats", "Seats for each voice", N), f("about", "Description", A)]}}},
    "projects": {"title": "Global Virtual Choir Studio", "about": "One song, many countries. Each singer sends a recording of the own part.", "need": "music.manage", "public": "/global-choir",
        "kinds": {"project": {"one": "Project", "many": "Projects", "add": "New project", "make": "lead", "see": "member", "public": True, "dates": True, "song": True, "people": "Singers", "apply": True, "files": "Recordings", "audio": True, "voices": True, "fields": [
            f("about", "Description", A, req=True), f("needs", "What a singer needs", A, hint="For example: voice, headphones, a quiet room"), f("guide", "Guide recording (link)", U), f("tempo", "Tempo (beats in a minute)", N), f("deadline", "Send recordings until", D),
            f("steps", "Steps of the production", "check", hint="For example: choose the singers, check recordings, mix, approval"), f("final", "Finished performance (YouTube link)", U)]}}},
    "compositions": {"title": "Music Composition & Arrangement Studio", "about": "Write and arrange songs together. Every version is kept.", "need": "music.manage",
        "kinds": {"work": {"one": "Composition", "many": "Compositions and arrangements", "add": "New composition", "make": "member", "see": "member", "people": "Contributors", "edit": "people", "files": "Sheet music and recordings", "audio": True, "voices": True, "fields": [
            f("type", "Type", "select", "Composition", "Arrangement", req=True), f("composer", "Composer"), f("arranger", "Arranger"), f("language", "Language", "select", *LANGS), f("key", "Key", hint="For example: G major"), f("tempo", "Tempo (beats in a minute)", N),
            f("about", "Idea and meaning", A), f("words", "Words of the song", A), *(f(v.lower(), v, A, hint="Notes for this voice, in letters or do-re-mi") for v in VOICES), f("rights", "Ownership and copyright", "select", *RIGHTS), f("credits", "Who did what", A)]}}},
    "audio": {"title": "Illuminatio Audio Production Studio", "about": "From the first recording to the approved song. CIMS measures each file, and people decide.", "need": "music.manage",
        "kinds": {"project": {"one": "Audio project", "many": "Audio projects", "add": "New audio project", "make": "lead", "see": "member", "dates": True, "song": True, "people": "Contributors", "files": "Recordings", "audio": True, "voices": True, "fields": [
            f("lead", "Supervisor"), f("about", "Description", A), f("place", "Where do we record?"), f("tasks", "Production tasks", "check", hint="For example: record, choose, cut, mix, listen together, approve"), f("mix", "Notes for the mix", A), f("final", "Finished song (link)", U)]}}},
    "concerts": {"title": "Live Concert Production Centre", "about": "Stage, sound, people and tasks for each performance.", "need": "events.manage",
        "kinds": {"plan": {"one": "Production plan", "many": "Production plans", "add": "Plan a concert", "make": "lead", "see": "member", "event": True, "people": "Production team", "files": "Documents", "programme": True, "fields": [
            f("about", "Overview", A), f("order", "Running order", "rows", cols=("Time", "Song or part", "Who", "Minutes")), f("sound", "Microphones and sound", "rows", cols=("Microphone", "Who", "Place on stage", "Notes")), f("stage", "Stage and voices", A, hint="Where does each voice stand? Who enters first?"),
            f("tech", "Technical checklist", "check", hint="For example: sound check, light, piano, water, screens"), f("tasks", "Tasks of the team", "check"), f("news", "Important announcements", A), f("review", "What went well, and what do we improve?", A)]}}},
    "research": {"title": "Music Research & Innovation Centre", "about": "Studies about singing, sacred music and new ideas for the choir.", "need": "documents.manage", "public": "/research", "browse": ["category"],
        "kinds": {"study": {"one": "Research project", "many": "Research projects", "add": "Send a proposal", "make": "member", "see": "member", "public": True, "dates": True, "people": "Researchers", "files": "Research documents", "fields": [
            f("category", "Category", "select", "Music education", "Choir performance", "African sacred music", "Voice", "Music technology", "Other", req=True), f("about", "Abstract", A, req=True), f("aims", "Objectives", A), f("method", "Methodology", A), f("findings", "Findings", A), f("open", "Do you look for people to work with?", "select", "No", "Yes"), f("refs", "References and thanks", A)]}}},
    "languages": {"title": "Multilingual Performance Centre", "about": "Programmes and meanings of songs in the language of the listener. A person checks every translation.", "need": "translations.manage", "public": "/performance",
        "kinds": {"text": {"one": "Performance text", "many": "Performance texts", "add": "New text", "make": "member", "see": "member", "public": True, "event": True, "song": True, "fields": [
            f("type", "Type", "select", "Programme", "Meaning of a song", "Caption", "Introduction", req=True), f("source", "Language of the original", "select", "English", "Kinyarwanda", "French", "Kiswahili", "Latin"), f("en", "English", A), f("rw", "Kinyarwanda", A), f("fr", "French", A), f("sw", "Kiswahili", A),
            f("context", "Culture and language: what should a translator know?", A), f("translator", "Translator"), f("rights", "Copyright and permission", "select", *RIGHTS, hint="Words of a song are public only with permission.")]}}},
    "strategy": {"title": "Illuminatio Strategic Sustainability Centre", "about": "Where the choir goes in one year and in five years.", "need": "reports.annual",
        "kinds": {"goal": {"one": "Goal", "many": "Goals", "add": "New goal", "make": "lead", "see": "member", "dates": True, "progress": True, "people": "Responsible people", "files": "Documents", "roadmap": True, "fields": [
                f("area", "Area", "select", "Members and community", "Musical excellence", "Leadership", "Financial sustainability", "Digital work", "International partners", "Cultural heritage", "Youth and alumni", "Spiritual growth", "Community service", req=True), f("plan", "Plan", "select", "One year", "Five years"), f("about", "What do we want to reach?", A, req=True),
                f("measure", "How do we measure it?"), f("target", "Target"), f("now", "Today"), f("team", "Committee or group"), f("budget", "Planned money", N, private=True), f("steps", "Steps", "check")]},
            "risk": {"one": "Risk", "many": "Risks", "add": "Write down a risk", "make": "lead", "see": "lead", "parent": "goal", "dates": True, "fields": [
                f("type", "Subject", "select", "Money", "Daily work", "Music", "Activities", "Technology and security", "Personal data", "Change of leaders", "Places and transport", "Good name", "Safety of members"), f("chance", "How likely?", "select", "Low", "Medium", "High", req=True), f("harm", "How serious?", "select", "Low", "Medium", "High", req=True), f("about", "What can happen?", A), f("answer", "What do we do about it?", A), f("steps", "Steps", "check"), f("happened", "Did it happen? What was done?", A)]},
            "review": {"one": "Review", "many": "Reviews of the plan", "add": "Write a review", "make": "lead", "see": "member", "dates": True, "files": "Reports", "fields": [
                f("good", "What did we reach?", A, req=True), f("late", "What is late, and why?", A), f("next", "What do we change?", A)]}}},
    "brand": {"title": "Illuminatio Brand & Identity Centre", "about": "One choir, one look: logos, templates and rules that everybody may use.", "need": "brand.manage", "browse": ["type"],
        "kinds": {"asset": {"one": "Brand file", "many": "Brand files and templates", "add": "Send a file or template", "make": "member", "see": "member", "files": "Files", "fields": [
                f("type", "Type", "select", "Logo", "Background picture", "Event poster", "Official photograph", "Document template", "Presentation template", "Social media template", "Email signature", "Uniform picture", req=True), f("edition", "Version", hint="For example: 2027 or 2.0"),
                f("about", "What is it for?", A), f("use", "How may it be used?", A, hint="For example: never change the colours, keep free space around the logo"), f("rights", "Copyright and permission", "select", *RIGHTS, req=True), f("owner", "Who made it?")]},
            "rule": {"one": "Rule", "many": "Rules for the look", "add": "Write a rule", "make": "lead", "see": "member", "files": "Examples", "fields": [
                f("type", "Subject", "select", "Logo", "Colours", "Writing", "Photographs", "Social media", "Documents", "Email", "Uniform", "Events", req=True), f("about", "The rule", A, req=True), f("good", "Good examples", A), f("bad", "Please avoid", A)]}}},
    "uniform": {"title": "Uniform & Appearance Management", "about": "What we wear at rehearsals, at Mass and at concerts, and who takes care of it.", "need": "inventory.manage", "browse": ["type"],
        "kinds": {"dress": {"one": "Dress", "many": "Official dress", "add": "Add a dress", "make": "lead", "see": "member", "files": "Pictures of the dress", "fields": [
                f("type", "Occasion", "select", "Rehearsal", "Holy Mass", "Concert", "Special event", "Journey", "Family day", req=True), f("colours", "Colours", hint="For example: white, navy and gold"), f("parts", "Parts of the dress", "rows", cols=("Part", "Colour", "Who brings it?")),
                f("about", "Description", A), f("choice", "Choices for everybody", A, hint="Each person chooses the variant that fits: skirt, trousers, longer sleeves or a head covering."), f("care", "Washing and care", A), f("replace", "What to do when it is damaged or too small?", A)]},
            "instruction": {"one": "Dress for an activity", "many": "Dress for activities", "add": "Choose the dress for an activity", "make": "lead", "see": "member", "event": True, "need_event": True, "parent": "dress", "need_parent": True, "tells": True, "fields": [
                f("about", "What should members know?", A, hint="For example: the uniforms are given out at 14:00"), f("bring", "Please bring", "check")]}}},
    "governance": {"title": "Leadership & Governance Centre", "about": "Who decides what, with which rules, and for how long.", "need": "governance.manage",
        "kinds": {"policy": {"one": "Rule or policy", "many": "Rules and policies", "add": "Add a rule", "make": "lead", "see": "member", "dates": True, "files": "Documents", "fields": [
                f("type", "Subject", "select", "Leadership", "Members", "Money", "Music", "Safety", "Data and technology", "Communication", "Other", req=True), f("about", "The rule in simple words", A, req=True), f("steps", "How do we decide?", A), f("who", "Who is responsible?"), f("adopted", "Accepted by", hint="For example: general meeting of 14 March 2027")]},
            "duty": {"one": "Responsibility", "many": "Who is responsible for what", "add": "Write down a responsibility", "make": "lead", "see": "member", "fields": [
                f("rows", "Work and people", "rows", cols=("Work or decision", "Prepares", "Decides", "Must be told")), f("limits", "What does this office not decide?", A), f("about", "Note", A)]},
            "appointment": {"one": "Appointment", "many": "Appointments", "add": "Write down an appointment", "make": "lead", "see": "member", "dates": True, "files": "Letters", "fields": [
                f("person", "Name", req=True), f("office", "Office", req=True), f("how", "How was the person chosen?", "select", "Election", "Appointment", "For the time being", req=True), f("about", "Note", A)]},
            "interest": {"one": "Declaration of interests", "many": "Declarations of interests", "add": "Declare an interest", "make": "member", "see": "own", "secret": True, "fields": [
                f("about", "Which decision could touch your own interest, your family or your work?", A, req=True, hint="For example: the choir wants to buy uniforms from the shop of my brother."), f("answer", "What did the leaders decide?", A)]}}},
    "excellence": {"title": "Musical Excellence Centre", "about": "What we want to improve in our music this year, together and fairly.", "need": "music.teach", "browse": ["voice"],
        "kinds": {"aim": {"one": "Musical goal", "many": "Musical goals", "add": "New musical goal", "make": "lead", "see": "member", "dates": True, "progress": True, "roadmap": True, "fields": [
                f("voice", "For", "select", "Whole choir", *VOICES, req=True), f("area", "Subject", "select", "Pitch", "Rhythm", "Breathing", "Pronunciation", "Harmony", "Reading notes", "Expression", "Repertoire", "Rehearsal discipline", req=True), f("about", "What do we want to reach?", A, req=True),
                f("measure", "How do we hear that we reached it?"), f("steps", "Steps", "check")]},
            "song": {"one": "Song target", "many": "Song targets", "add": "Prepare a song", "make": "lead", "see": "member", "dates": True, "song": True, "need_song": True, "progress": True, "parent": "aim", "fields": [
                f("voice", "For", "select", "Whole choir", *VOICES, req=True), f("about", "What must be ready?", A, req=True), f("steps", "Steps", "check", hint="For example: notes, words, breathing, dynamics, by heart")]},
            "review": {"one": "Review of our singing", "many": "Reviews of our singing", "add": "Write a review of our singing", "make": "lead", "see": "member", "event": True, "files": "Recordings", "audio": True, "fields": [
                f("voice", "For", "select", "Whole choir", *VOICES, req=True), f("points", "What did we hear?", "rows", cols=("Subject", "What was good", "Next step")), f("about", "Summary", A, req=True, hint="Write about the choir or a voice, never about one person."), f("next", "What do we practise now?", A)]},
            "personal": {"one": "Personal plan", "many": "Personal plans", "add": "Write a personal plan", "make": "lead", "see": "people", "dates": True, "people": "For whom", "fields": [
                f("good", "What is already good?", A, req=True), f("about", "What do we improve together?", A, req=True), f("steps", "Steps", "check"), f("help", "Who helps?"), f("result", "What was reached?", A)]}}},
    "production": {"title": "Annual Music Production Centre", "about": "From the plan of the year to the published song, step by step.", "need": "music.manage",
        "kinds": {"piece": {"one": "Song to record", "many": "Songs to record", "add": "Add a song to record", "make": "lead", "see": "member", "dates": True, "song": True, "need_song": True, "parent": "plan", "need_parent": True, "people": "Team", "files": "Recordings", "audio": True, "voices": True, "fields": [
                f("type", "Type", "select", "Audio", "Video", "Audio and video", req=True), f("stage", "Step", "select", *STAGES, req=True), f("lead", "Who is responsible?"), f("sessions", "Dates for recording", "rows", cols=("Voice or group", "Date and time", "Place", "Who leads?")),
                f("rights", "Copyright and permission", "select", *RIGHTS, req=True, hint="Without a permission the song cannot be approved or published."), f("owner", "Who owns the song?"), f("tasks", "Tasks", "check", hint="For example: rehearse, record, choose, mix, listen together"), f("review", "What did we hear? What must change?", A), f("final", "Finished song or video (link)", U), f("approved_by", "Approved for publication by")]},
            "plan": {"one": "Year plan", "many": "Year plans", "add": "Plan a production year", "make": "lead", "see": "member", "dates": True, "people": "Production team", "files": "Documents", "roadmap": True, "fields": [
                f("about", "What do we want to record this year?", A, req=True), f("target", "How many songs?", N), f("budget", "Planned money", N, private=True), f("steps", "Steps", "check")]},
            "album": {"one": "Album or video series", "many": "Albums and video series", "add": "Plan an album", "make": "lead", "see": "member", "dates": True, "parent": "plan", "files": "Cover and documents", "fields": [
                f("type", "Type", "select", "Album", "Single", "Video series", "Live recording", req=True), f("tracks", "Songs in the right order", "rows", cols=("Song", "Minutes", "Composer")), f("about", "Description", A), f("thanks", "Who did what", A), f("final", "Where can people listen? (link)", U)]},
            "licence": {"one": "Permission", "many": "Permissions", "add": "Write down a permission", "make": "lead", "see": "lead", "dates": True, "song": True, "files": "Proof", "fields": [
                f("owner", "Who gave the permission?", req=True), f("allowed", "What is allowed?", "select", "Sing it", "Record it", "Publish it", "Change or arrange it", "Everything", req=True), f("terms", "Conditions and price", A), f("contact", "Contact", private=True)]}}},
    "green": {"title": "Green Choir & Sustainable Events Centre", "about": "Less paper, less waste and shared transport.", "need": "social.manage",
        "kinds": {"action": {"one": "Green action", "many": "Green actions", "add": "Propose an action", "make": "member", "see": "member", "dates": True, "event": True, "progress": True, "people": "Helpers", "join": True, "files": "Pictures and documents", "fields": [
            f("type", "Type", "select", "Paperless event", "Shared transport", "Less waste", "Reusable materials", "Awareness", "Planting trees", "Other", req=True), f("about", "Description", A), f("check", "Checklist for a green event", "check"),
            f("sheets", "Sheets of paper saved", N), f("cars", "Cars left at home", N), f("bottles", "Plastic bottles avoided", N), f("trees", "Trees planted", N), f("how", "How were the numbers counted?", hint="For example: 120 programmes on the phone, 2 sheets each", half=False)]}}},
    "venues": {"title": "Smart Venue & Facility Management", "about": "Rooms and halls: who uses them, when, and what must be repaired.", "need": "events.manage",
        "kinds": {"venue": {"one": "Venue", "many": "Venues", "add": "Add a venue", "make": "lead", "see": "member", "files": "Pictures and documents", "fields": [
                f("place", "Address", req=True), f("capacity", "How many people?", N), f("map", "Map link", U), f("about", "Description", A), f("equipment", "Equipment", A), f("access", "Accessibility", A, hint="For example: ramp, toilets, seats near the door"), f("rules", "Rules for booking", A), f("contact", "Contact person", private=True)]},
            "booking": {"one": "Booking", "many": "Bookings", "add": "Ask for a venue", "make": "member", "see": "member", "times": True, "parent": "venue", "need_parent": True, "event": True, "fields": [f("people", "How many people?", N), f("about", "What for?", A)]},
            "repair": {"one": "Repair", "many": "Repairs", "add": "Report a problem", "make": "member", "see": "member", "parent": "venue", "need_parent": True, "fields": [f("about", "What is broken?", A, req=True), f("urgent", "How urgent?", "select", "Low", "Medium", "High"), f("answer", "What was done?", A)]}}},
    "inclusion": {"title": "Inclusive Participation Centre", "about": "Everybody can take part. Ask for what you need, in private.", "need": "care.welfare",
        "kinds": {"support": {"one": "Support request", "many": "Support requests", "add": "Ask for support", "make": "member", "see": "own", "secret": True, "fields": [
                f("type", "What do you need?", "select", "Larger print", "Easier access to the hall", "Seat during singing", "Help with hearing or seeing", "Transport", "More time to learn", "Other", req=True), f("about", "Tell us more", A, req=True), f("answer", "Answer of the leaders", A)]},
            "idea": {"one": "Idea", "many": "Ideas for better access", "add": "Send an idea", "make": "member", "see": "member", "fields": [f("about", "What can we improve?", A, req=True), f("answer", "What we did", A)]}}},
}

STATUS = {"draft": "Draft", "waiting": "Waits for a decision", "returned": "Sent back", "approved": "Accepted", "running": "In progress", "done": "Completed", "stopped": "Stopped"}
OPEN = ("approved", "running", "done")
FREE = ("Free to share", "Permission given")


def kind_of(centre: str, kind: str) -> dict | None:
    return CENTRES.get(centre, {}).get("kinds", {}).get(kind)
