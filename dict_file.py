# -------------------------------------------------------------
# GRAMMAR TABLE markov file
# -------------------------------------------------------------
GRAMMAR_TABLE = {
    "preparation": {"movement", "turn", "jump"},
    "linking": {"movement", "turn", "jump", "position"},
    "jump": {"position", "linking", "preparation"},
    "turn": {"position", "linking", "preparation"},
    "position": {"movement", "linking"},
    "movement": {"movement", "turn", "jump", "position", "linking"},
    "movement_quality": {"movement", "position"},
    "orientation": {"position", "movement"},
    "position_in_space": {"movement", "position"},
    "partnering": {"movement", "position"},
    "modifier": {"movement", "turn", "jump", "position"},
    "adagio": {"movement", "position", "movement_quality"},
    "turn_direction": {"turn"} 
}

groups = {

    # Jumps
    "jump": [
        "jump", "jumping", "jumps",
        "leap", "leaping", "leaps",
        "sauté", "saute", "saut",
        "jeté", "jete",
        "assemblé", "assemble",
        "sissonne", "changement"
    ],

    # Turns
    "turn": [
        "turn", "turning", "spin",
        "pirouette",
        "détourné", "detourne",
        "soutenu",
        "chaîné", "chaine",
        "piqué turn", "pique turn"
    ],

    # Static poses / arm/leg shapes / body positions
    "position": [
        "pose", "posture",
        "arabesque", "attitude",
        "écarté", "ecarte",
        "first position", "second position", "third position",
        "fourth position", "fifth position"
    ],

    # Spatial placement
    "position_in_space": [
        "terre", "ground", "floor",
        "en l’air", "en l'air", "in the air", "air",
        "coté", "côté",
        "en diagonale", "diagonal"
    ],

    # Direction of travel
    "direction": [
        "forward", "backward", "sideways", "to the side",
        "up", "down",
        "en avant", "en arrière", "en arriere",
        "de côté", "de cote",
        "en diagonale"
    ],

    # Linking steps
    "linking": [
        "glide", "slide", "glissade",
        "chassé", "chasse",
        "walk", "pas marché", "marche",
        "transition", "connecting", "link", "linking step"
    ],

    # Preparatory
    "preparation": [
        "preparation", "preparatory", "prepare", "prep",
        "preparatory step", "preparatory movement",
        "plié", "plie", "relevé", "releve"
    ],

    # Movement quality
    "movement_quality": [
        "adagio", "slow", "soft", "sustained",
        "controlled", "smooth",
        "lively", "fast", "quick", "brisk"
    ],

    # Partnering
    "partnering": [
        "partner", "partnering", "lift",
        "supported", "supporting",
        "pas de deux"
    ],

    # General movement
    "movement": [
        "movement", "step", "action", "technique",
        "fondu", "waltz", "tendu", "degagé", "degage",
        "battement", "battu", "ballonné", "ballonne",
        "glissade", "chassé", "chasse"
    ],

    # Orientation (épaulement/facing)
    "orientation": [
        "facing", "en face",
        "crossed", "croisé", "croise",
        "open", "effacé", "efface",
        "écarté", "ecarte",
        "audience", "front"
    ],

    # Turn direction
    "turn_direction": [
        "en dedans", "inward",
        "en dehors", "outward"
    ],

    # Modifiers
    "modifier": [
        "demi", "grand", "grande", "petit", "petite"
    ],
}


# Relationship patterns: (compiled_regex, rel_type, has_targets)
# has_targets=True means group(1) holds one *or more* step names to split & normalize
REL_PATTERNS_RAW = [

    # -----------------------------
    # 1) PREPARATORY / SEQUENCING
    # -----------------------------

    (r"\b(?:is\s+)?preceded by ([a-zA-ZÀ-ÿ' \-/,&]+)", "prepares", True),
    (r"\bpreparatory (?:step|movement)(?: such as)? ([a-zA-ZÀ-ÿ' \-/,&]+)", "prepares", True),
    (r"\blead[- ]?in step ([a-zA-ZÀ-ÿ' \-/,&]+)", "prepares", True),
    (r"\bprepares for ([a-zA-ZÀ-ÿ' \-/,&]+)", "prepares", True),
    (r"\bto prepare for ([a-zA-ZÀ-ÿ' \-/,&]+)", "prepares", True),
    (r"\bfrom a ([a-zA-ZÀ-ÿ' \-/,&]+) preparation\b", "prepares", True),

    (r"\b(?:is\s+)?followed by (?:a\s+)?([a-zA-ZÀ-ÿ' \-/,&]+)", "follows_with", True),
    (r"\bfinishes? in ([a-zA-ZÀ-ÿ' \-/,&]+)", "follows_with", True),

    (r"\btransitions? (?:to|into) ([a-zA-ZÀ-ÿ' \-/,&]+)", "transitions_to", True),
    (r"\bcontinues into ([a-zA-ZÀ-ÿ' \-/,&]+)", "transitions_to", True),
    (r"\bchanges to ([a-zA-ZÀ-ÿ' \-/,&]+)", "transitions_to", True),


    # -----------------------------
    # 2) TRAVEL / DIRECTION
    # -----------------------------

    (r"\btravell?ing (forward|backward|sideways|to the side)\b", "direction_travel", False),
    (r"\bmoving (forward|backward|sideways|to the side)\b", "direction_travel", False),
    (r"\btravels? to the (front|back|side)\b", "direction_travel", False),
    (r"\bsteps? (forward|backward|sideways)\b", "direction_travel", False),
    (r"\bprogresses (forward|backward|sideways)\b", "direction_travel", False),

    # French variants
    (r"\ben avant\b", "direction_travel_forward", False),
    (r"\ben arri[èe]re\b", "direction_travel_backward", False),
    (r"\bde c[ôo]t[ée]\b", "direction_travel_side", False),
    (r"\ben diagonale\b", "direction_travel_diagonal", False),

    (r"\btravell?ing (?:in a )?(diagonal|circular|spiral) direction\b", "direction_path", False),


    # -----------------------------
    # 3) WEIGHT TRANSFER / SUPPORT LEG
    # -----------------------------

    (r"\btransfer(?:s)? weight (?:onto|to) ([a-zA-ZÀ-ÿ' \-]+)", "weight_transfer", True),
    (r"\bweight shifts? to ([a-zA-ZÀ-ÿ' \-]+)", "weight_transfer", True),
    (r"\bonto the (supporting|working) leg\b", "support_leg", False),
    (r"\bfrom the (supporting|working) leg\b", "support_leg", False),


    # -----------------------------
    # 4) SPATIAL / HEIGHT / LANDING
    # -----------------------------

    (r"\bon the (ground|floor)\b", "positional", False),
    (r"\bin the air\b", "positional", False),
    (r"\ben l[’']?air\b", "positional", False),
    (r"\b[àa] terre\b", "positional", False),

    (r"\bat (low|medium|high) level\b", "height_level", False),
    (r"\bto (hip|shoulder) height\b", "height_level", False),

    (r"\bland(?:s)? in ([a-zA-ZÀ-ÿ' \-/,&]+)", "landing_to", True),


    # -----------------------------
    # 5) ORIENTATION / ÉPAULEMENT
    # -----------------------------

    (r"\bfacing (?:towards )?(?:the )?(audience|front)\b", "orientation_facing", False),
    (r"\bcrossed to (?:the )?(audience|front)\b", "orientation_cross", False),
    (r"\bcrois[ée]\b", "orientation_cross", False),
    (r"\beffac[ée]\b", "orientation_open", False),
    (r"\bopen to (?:the )?(audience|front)\b", "orientation_open", False),
    (r"\ben face\b", "orientation_front", False),


    # -----------------------------
    # 6) TURN DIRECTION
    # -----------------------------

    (r"\bturn(?:ing)? (inward|outward)\b", "turn_direction", False),
    (r"\brotate(?:s|d)? (inward|outward)\b", "turn_direction", False),
    (r"\ben dedans\b", "turn_direction_in", False),
    (r"\ben dehors\b", "turn_direction_out", False),
    (r"\bwhip[s]? into a turn\b", "turn_acceleration", False),


    # -----------------------------
    # 7) EXECUTION QUALITY
    # -----------------------------

    (r"\b(slowly|softly|smoothly|sharply|quickly|lightly|briskly|energetically)\b", "movement_quality_word", False),
    (r"\b(sustained|sudden|sharp|smooth|large|small|fluid|strong|gentle)\b", "movement_quality_word", False),


    # -----------------------------
    # 8) OPEN/CLOSE
    # -----------------------------

    (r"\bopens? (?:to|into) ([a-zA-ZÀ-ÿ' \-/,&]+)", "opens_into", True),
    (r"\bcloses? (?:to|into|in) ([a-zA-ZÀ-ÿ' \-/,&]+)", "closes_into", True),
    (r"\bdraws? up to ([a-zA-ZÀ-ÿ' \-/,&]+)", "closes_into", True),


    # -----------------------------
    # 9) ORIGIN / STARTING
    # -----------------------------

    (r"\bfrom (?:a|the) ([a-zA-ZÀ-ÿ' \-/,&]+) position\b", "starts_from", True),
    (r"\bstarting in ([a-zA-ZÀ-ÿ' \-/,&]+)", "starts_from", True),
]