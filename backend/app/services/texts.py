"""The most important emails in four languages. A fluent speaker should review the translations."""

T: dict[str, dict[str, str]] = {
    "hello": {"en": "Hello {name},", "fr": "Bonjour {name},", "rw": "Muraho {name},", "sw": "Habari {name},"},
    "open": {"en": "Open CIMS", "fr": "Ouvrir CIMS", "rw": "Fungura CIMS", "sw": "Fungua CIMS"},
    "verify.title": {"en": "Confirm your email for CIMS", "fr": "Confirmez votre adresse e-mail pour CIMS", "rw": "Emeza imeri yawe kuri CIMS", "sw": "Thibitisha barua pepe yako ya CIMS"},
    "verify": {"en": "Please confirm this email address. The link works once and expires in 24 hours.",
               "fr": "Veuillez confirmer cette adresse e-mail. Le lien fonctionne une seule fois et expire dans 24 heures.",
               "rw": "Nyamuneka emeza iyi imeri. Iyi link ikora rimwe gusa kandi irangira nyuma y'amasaha 24.",
               "sw": "Tafadhali thibitisha barua pepe hii. Kiungo hufanya kazi mara moja tu na huisha baada ya saa 24."},
    "verify.ignore": {"en": "If you did not create a CIMS account, you can ignore this message.", "fr": "Si vous n'avez pas créé de compte CIMS, ignorez ce message.",
                      "rw": "Niba utarafunguye konti ya CIMS, irengagize ubu butumwa.", "sw": "Ikiwa hukufungua akaunti ya CIMS, puuza ujumbe huu."},
    "verify.button": {"en": "Confirm my email", "fr": "Confirmer mon adresse", "rw": "Emeza imeri yanjye", "sw": "Thibitisha barua pepe yangu"},
    "reset.title": {"en": "Reset your CIMS password", "fr": "Réinitialisez votre mot de passe CIMS", "rw": "Hindura ijambo ry'ibanga rya CIMS", "sw": "Badilisha nenosiri lako la CIMS"},
    "reset": {"en": "Use this link to choose a new password. It works once and expires in 1 hour.", "fr": "Utilisez ce lien pour choisir un nouveau mot de passe. Il fonctionne une seule fois et expire dans 1 heure.",
              "rw": "Koresha iyi link uhitemo ijambo ry'ibanga rishya. Ikora rimwe gusa kandi irangira nyuma y'isaha 1.", "sw": "Tumia kiungo hiki kuchagua nenosiri jipya. Hufanya kazi mara moja tu na huisha baada ya saa 1."},
    "reset.ignore": {"en": "If you did not ask for this, your password is unchanged and you can ignore this message.", "fr": "Si vous n'avez rien demandé, votre mot de passe est inchangé et vous pouvez ignorer ce message.",
                     "rw": "Niba atari wowe wabisabye, ijambo ry'ibanga ryawe ntiryahindutse; irengagize ubu butumwa.", "sw": "Ikiwa hukuomba hili, nenosiri lako halijabadilika; puuza ujumbe huu."},
    "reset.button": {"en": "Choose a new password", "fr": "Choisir un nouveau mot de passe", "rw": "Hitamo ijambo ry'ibanga rishya", "sw": "Chagua nenosiri jipya"},
    "approved.title": {"en": "Welcome to Chorale Illuminatio!", "fr": "Bienvenue à la Chorale Illuminatio !", "rw": "Murakaza neza muri Chorale Illuminatio!", "sw": "Karibu Chorale Illuminatio!"},
    "approved": {"en": "Your membership is approved. Your member area is open.", "fr": "Votre adhésion est approuvée. Votre espace membre est ouvert.",
                 "rw": "Ubunyamuryango bwawe bwemejwe. Urubuga rw'abanyamuryango rurafunguye.", "sw": "Uanachama wako umeidhinishwa. Eneo lako la wanachama limefunguliwa."},
    "rejected.title": {"en": "About your membership application", "fr": "Au sujet de votre demande d'adhésion", "rw": "Ku byerekeye ubusabe bwawe", "sw": "Kuhusu ombi lako la uanachama"},
    "rejected": {"en": "Your application was not accepted this time.", "fr": "Votre demande n'a pas été acceptée cette fois.", "rw": "Ubusabe bwawe ntibwemewe kuri iyi nshuro.", "sw": "Ombi lako halikukubaliwa kwa wakati huu."},
    "info_requested.title": {"en": "We need a little more information", "fr": "Il nous faut quelques informations de plus", "rw": "Dukeneye andi makuru make", "sw": "Tunahitaji taarifa zaidi kidogo"},
    "info_requested": {"en": "Please update your profile so we can continue with your application.", "fr": "Veuillez mettre à jour votre profil afin que nous puissions poursuivre l'examen de votre demande.",
                       "rw": "Nyamuneka vugurura umwirondoro wawe kugira ngo dukomeze ubusabe bwawe.", "sw": "Tafadhali sasisha wasifu wako ili tuendelee na ombi lako."},
    "received.title": {"en": "We received your application", "fr": "Nous avons reçu votre demande", "rw": "Twakiriye ubusabe bwawe", "sw": "Tumepokea ombi lako"},
    "received": {"en": "Thank you for your wish to join us. Please complete your profile, because it helps our leaders to decide. We will write to you again.", "fr": "Merci de vouloir nous rejoindre. Complétez votre profil, car il aide nos responsables à décider. Nous vous écrirons de nouveau.",
                 "rw": "Murakoze kwifuza kuza muri twe. Uzuza umwirondoro wawe, kuko ufasha abayobozi gufata icyemezo. Tuzongera kukwandikira.", "sw": "Asante kwa kutaka kujiunga nasi. Tafadhali kamilisha wasifu wako, kwa sababu unawasaidia viongozi wetu kuamua. Tutakuandikia tena."},
    "digest.title": {"en": "News for you in CIMS", "fr": "Des nouvelles pour vous dans CIMS", "rw": "Amakuru yawe muri CIMS", "sw": "Habari zako katika CIMS"},
    "digest": {"en": "This is new since yesterday:", "fr": "Voici les nouveautés depuis hier :", "rw": "Ibi ni bishya kuva ejo:", "sw": "Haya ni mapya tangu jana:"},
    "digest.end": {"en": "You can stop these emails in your profile.", "fr": "Vous pouvez arrêter ces e-mails dans votre profil.", "rw": "Ushobora guhagarika izi imeri mu mwirondoro wawe.", "sw": "Unaweza kusimamisha barua pepe hizi kwenye wasifu wako."},
    "birthday": {"en": "Happy birthday, {name}!", "fr": "Joyeux anniversaire, {name} !", "rw": "Isabukuru nziza, {name}!", "sw": "Heri ya siku ya kuzaliwa, {name}!"},
}


# What the Admin can change, in groups. The words in braces are filled in by CIMS.
GROUPS = [("Every email", ["hello", "open"]), ("Confirm the address", ["verify.title", "verify", "verify.ignore", "verify.button"]), ("New password", ["reset.title", "reset", "reset.ignore", "reset.button"]),
          ("Application received", ["received.title", "received"]), ("Application approved", ["approved.title", "approved"]), ("More information needed", ["info_requested.title", "info_requested"]),
          ("Application not accepted", ["rejected.title", "rejected"]), ("Birthday", ["birthday"]), ("Daily news", ["digest.title", "digest", "digest.end"])]


def say(db, lang: str, key: str, **values: str) -> str:
    """The choir's own text, or the built-in one. Only {name} is filled in, so no other text can break an email."""
    from ..models import EmailText
    own = db.get(EmailText, (key, lang))
    t = own.text if own else T[key].get(lang, T[key]["en"])
    for k, v in values.items():
        t = t.replace("{" + k + "}", str(v))
    return t
