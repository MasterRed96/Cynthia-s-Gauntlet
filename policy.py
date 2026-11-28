"""Optimal Battle Policy (Generalized for any Gen 1-4 Pokemon).

Rule-compliant:
- Uses state-provided stats/moves when available.
- Falls back to public Gen 1-4 base stats (Pokédex data) — NOT Cynthia's
  hidden variant.
- Infers opponent threat generically from typing (STAB + common coverage),
  not from any variant-specific moveset.

[SAC] Forced-switch sacrifice: on a forced switch (after a faint, not a
tactical switch), send in Pichu.  Pichu stays in and fights until it faints,
then the real counter comes in on the next forced switch — so the counter
does not eat the hit that killed the sacrifice.  While Pichu is active,
tactical switching is suppressed so it cannot be pulled back out.
"""

_TYPE_CHART = {
    "normal":   (set(), {"rock", "steel"}, {"ghost"}),
    "fire":     ({"grass", "ice", "bug", "steel"}, {"fire", "water", "rock", "dragon"}, set()),
    "water":    ({"fire", "ground", "rock"}, {"water", "grass", "dragon"}, set()),
    "grass":    ({"water", "ground", "rock"}, {"fire", "grass", "poison", "flying", "bug", "dragon", "steel"}, set()),
    "electric": ({"water", "flying"}, {"electric", "grass", "dragon"}, {"ground"}),
    "ice":      ({"grass", "ground", "flying", "dragon"}, {"fire", "water", "ice", "steel"}, set()),
    "fighting": ({"normal", "ice", "rock", "dark", "steel"}, {"poison", "flying", "psychic", "bug"}, {"ghost"}),
    "poison":   ({"grass"}, {"poison", "ground", "rock", "ghost"}, {"steel"}),
    "ground":   ({"fire", "electric", "poison", "rock", "steel"}, {"grass", "bug"}, {"flying"}),
    "flying":   ({"grass", "fighting", "bug"}, {"electric", "rock", "steel"}, set()),
    "psychic":  ({"fighting", "poison"}, {"psychic", "steel"}, {"dark"}),
    "bug":      ({"grass", "psychic", "dark"}, {"fire", "fighting", "poison", "flying", "ghost", "steel"}, set()),
    "rock":     ({"fire", "ice", "flying", "bug"}, {"fighting", "ground", "steel"}, set()),
    "ghost":    ({"psychic", "ghost"}, {"dark", "steel"}, {"normal"}),
    "dragon":   ({"dragon"}, {"steel"}, set()),
    "dark":     ({"psychic", "ghost"}, {"fighting", "dark", "steel"}, set()),
    "steel":    ({"ice", "rock"}, {"fire", "water", "electric", "steel"}, set()),
}

_PRIORITY = {
    "ice-shard": 1, "extreme-speed": 2, "quick-attack": 1, "bullet-punch": 1,
    "mach-punch": 1, "vacuum-wave": 1, "shadow-sneak": 1, "aqua-jet": 1,
}

# [SAC] The only sacrificial pawn.  Used on forced switches.
_SACRIFICE = "pichu"

_STAGE_MULT = {
    0: 1.0, 1: 1.5, 2: 2.0, 3: 2.5, 4: 3.0, 5: 3.5, 6: 4.0,
    -1: 0.66, -2: 0.5, -3: 0.4, -4: 0.33, -5: 0.28, -6: 0.25,
}

# ---------------------------------------------------------------------------
# Public Gen 1-4 base stats (HP, Atk, Def, SpA, SpD, Spe).  Pokédex data,
# not Cynthia-specific.  Extend freely; unknown species use typing fallback.
# ---------------------------------------------------------------------------
_BASE_STATS = {
    # Gen 1
    "venusaur":(80,82,83,100,100,80), "charizard":(78,84,78,109,85,100),
    "blastoise":(79,83,100,85,105,78), "butterfree":(60,45,50,90,80,70),
    "beedrill":(65,90,40,45,80,75), "pidgeot":(83,80,75,70,70,101),
    "raticate":(55,81,60,50,70,97), "fearow":(65,90,65,61,61,100),
    "arbok":(60,95,69,65,79,80), "raichu":(60,90,55,90,80,110),
    "sandslash":(75,100,110,45,55,65), "nidoqueen":(90,92,87,75,85,76),
    "nidoking":(81,102,77,85,75,85), "clefable":(95,70,73,95,90,60),
    "ninetales":(73,76,75,81,100,100), "wigglytuff":(140,70,45,85,50,45),
    "golbat":(75,80,70,65,75,90), "vileplume":(75,80,85,110,90,50),
    "parasect":(60,95,80,60,80,30), "venomoth":(70,65,60,90,75,90),
    "dugtrio":(35,100,50,50,70,120), "persian":(65,70,60,65,65,115),
    "golduck":(80,82,78,95,80,85), "primeape":(65,105,60,60,70,95),
    "arcanine":(90,110,80,100,80,95), "poliwrath":(90,95,95,70,90,70),
    "alakazam":(55,50,45,135,95,120), "machamp":(90,130,80,65,85,55),
    "victreebel":(80,105,65,100,70,70), "tentacruel":(80,70,65,80,120,100),
    "golem":(80,120,130,55,65,45), "rapidash":(65,100,70,80,80,105),
    "slowbro":(95,75,110,100,80,30), "farfetchd":(52,90,55,58,62,60),
    "dodrio":(60,110,70,60,60,110), "dewgong":(90,70,80,70,95,70),
    "muk":(105,105,75,65,100,50), "cloyster":(50,95,180,85,45,70),
    "gengar":(60,65,60,130,75,110), "onix":(35,45,160,30,45,70),
    "hypno":(85,73,70,73,115,67), "kingler":(55,130,115,50,50,75),
    "electrode":(60,50,70,80,80,150), "exeggutor":(95,95,85,125,75,55),
    "marowak":(60,80,110,50,80,45), "hitmonlee":(50,120,53,35,110,87),
    "hitmonchan":(50,105,79,35,110,76), "lickitung":(90,55,75,60,75,30),
    "weezing":(65,90,120,85,70,60), "rhydon":(105,130,120,45,45,40),
    "chansey":(250,5,5,35,105,50), "tangela":(65,55,115,100,40,60),
    "kangaskhan":(105,95,80,40,80,90), "seadra":(55,65,95,95,45,85),
    "seaking":(80,92,65,65,80,68), "starmie":(60,75,85,100,85,115),
    "mrmime":(40,45,65,100,120,90), "scyther":(70,110,80,55,80,105),
    "jynx":(65,50,35,115,95,95), "electabuzz":(65,83,57,95,85,105),
    "magmar":(65,95,57,100,85,93), "pinsir":(65,125,100,55,70,85),
    "tauros":(75,100,95,40,70,110), "gyarados":(95,125,79,60,100,81),
    "lapras":(130,85,80,85,95,60), "ditto":(48,48,48,48,48,48),
    "vaporeon":(130,65,60,110,95,65), "jolteon":(65,65,60,110,95,130),
    "flareon":(65,130,60,95,110,65), "porygon":(65,60,70,85,75,40),
    "omastar":(70,60,125,115,70,55), "kabutops":(60,115,105,65,70,80),
    "aerodactyl":(80,105,65,60,75,130), "snorlax":(160,110,65,65,110,30),
    "articuno":(90,85,100,95,125,85), "zapdos":(90,90,85,125,90,100),
    "moltres":(90,100,90,125,85,90), "dragonite":(91,134,95,100,100,80),
    "mewtwo":(106,110,90,154,90,130), "mew":(100,100,100,100,100,100),
    # Gen 2
    "meganium":(80,82,100,83,100,80), "typhlosion":(78,84,78,109,85,100),
    "feraligatr":(85,105,100,79,83,78), "furret":(85,76,64,45,55,90),
    "noctowl":(100,50,50,86,96,70), "ledian":(55,35,50,55,110,85),
    "ariados":(70,90,70,60,70,40), "crobat":(85,90,80,70,80,130),
    "lanturn":(125,58,58,76,76,67), "togetic":(55,40,85,80,105,40),
    "xatu":(65,75,70,95,70,95), "ampharos":(90,75,85,115,90,55),
    "bellossom":(75,80,95,90,100,50), "azumarill":(100,50,80,60,80,50),
    "sudowoodo":(70,100,115,30,65,30), "politoed":(90,75,75,90,100,70),
    "jumpluff":(75,55,70,55,95,110), "aipom":(55,70,55,40,55,85),
    "sunflora":(75,75,55,105,85,30), "yanma":(65,65,45,75,45,95),
    "quagsire":(95,85,85,65,65,35), "espeon":(65,65,60,130,95,110),
    "umbreon":(95,65,110,60,130,65), "murkrow":(60,85,42,85,42,91),
    "slowking":(95,75,80,100,110,30), "misdreavus":(60,60,60,85,85,85),
    "wobbuffet":(190,33,58,33,58,33), "girafarig":(70,80,65,90,65,85),
    "forretress":(75,90,140,60,60,40), "dunsparce":(100,70,70,65,65,45),
    "gligar":(65,75,105,35,65,85), "steelix":(75,85,200,55,65,30),
    "granbull":(90,120,75,60,60,45), "qwilfish":(65,95,85,55,55,85),
    "scizor":(70,130,100,55,80,65), "heracross":(80,125,75,40,95,85),
    "sneasel":(55,95,55,35,75,115), "ursaring":(90,130,75,75,75,55),
    "magcargo":(60,50,120,90,80,30), "piloswine":(100,100,80,60,60,50),
    "corsola":(65,55,95,65,95,35), "octillery":(75,105,75,105,75,45),
    "mantine":(85,40,70,80,140,70), "skarmory":(65,80,140,40,70,70),
    "houndoom":(75,90,50,110,80,95), "kingdra":(75,95,95,95,95,85),
    "donphan":(90,120,120,60,60,50), "porygon2":(85,80,90,105,95,60),
    "stantler":(73,95,62,85,65,85), "hitmontop":(50,95,95,35,110,70),
    "miltank":(95,80,105,40,70,100), "blissey":(255,10,10,75,135,55),
    "raikou":(90,85,75,115,100,115), "entei":(115,115,85,90,75,100),
    "suicune":(100,75,115,90,115,85), "tyranitar":(100,134,110,95,100,61),
    "lugia":(106,90,130,90,154,110), "hooh":(106,130,90,110,154,90),
    "celebi":(100,100,100,100,100,100),
    # Gen 3
    "sceptile":(70,85,65,105,85,120), "blaziken":(80,120,70,110,70,80),
    "swampert":(100,110,90,85,90,60), "mightyena":(70,90,70,60,60,70),
    "linoone":(78,70,61,50,61,100), "beautifly":(60,70,50,100,50,65),
    "dustox":(60,50,70,50,90,65), "ludicolo":(80,70,70,90,100,70),
    "shiftry":(90,100,60,90,60,80), "swellow":(60,85,60,75,50,125),
    "pelipper":(60,50,100,95,70,65), "gardevoir":(68,65,65,125,115,80),
    "masquerain":(70,60,62,100,82,80), "breloom":(60,130,80,60,60,70),
    "slaking":(150,160,100,95,65,100), "ninjask":(61,90,45,50,50,160),
    "exploud":(104,91,63,91,73,68), "hariyama":(144,120,60,40,60,50),
    "delcatty":(70,65,65,55,55,90), "sableye":(50,75,75,65,65,50),
    "mawile":(50,85,85,55,55,50), "aggron":(70,110,180,60,60,50),
    "medicham":(60,60,75,60,75,80), "manectric":(70,75,60,105,60,105),
    "roselia":(50,60,45,100,80,65), "swalot":(100,73,83,73,83,55),
    "sharpedo":(70,120,40,95,40,95), "wailord":(170,90,45,90,45,60),
    "camerupt":(70,100,70,105,75,40), "torkoal":(70,85,140,85,70,20),
    "grumpig":(80,45,65,90,110,80), "flygon":(80,100,80,80,80,100),
    "zangoose":(73,115,60,60,60,90), "seviper":(73,100,60,100,60,65),
    "lunatone":(90,55,65,95,85,70), "solrock":(90,95,85,55,65,70),
    "whiscash":(110,78,73,76,71,60), "crawdaunt":(63,120,85,90,55,55),
    "claydol":(60,70,105,70,120,75), "cradily":(86,81,97,81,107,43),
    "armaldo":(75,125,100,70,80,45), "milotic":(95,60,79,100,125,81),
    "banette":(64,115,65,83,63,65), "dusclops":(40,70,130,60,130,25),
    "tropius":(99,68,83,72,87,51), "chimecho":(75,50,80,95,90,65),
    "absol":(65,130,60,75,60,75), "glalie":(80,80,80,80,80,80),
    "walrein":(110,80,90,95,90,65), "relicanth":(100,90,130,45,65,55),
    "salamence":(95,135,80,110,80,100), "metagross":(80,135,130,95,90,70),
    "regirock":(80,100,200,50,100,50), "regice":(80,50,100,100,200,50),
    "registeel":(80,75,150,75,150,50), "latias":(80,80,90,110,130,110),
    "latios":(80,90,80,130,110,110), "kyogre":(100,100,90,150,140,90),
    "groudon":(100,150,140,100,90,90), "rayquaza":(105,150,90,150,90,95),
    "jirachi":(100,100,100,100,100,100), "deoxys":(50,150,50,150,50,150),
    # Gen 4
    "torterra":(95,109,105,75,85,56), "infernape":(76,104,71,104,71,108),
    "empoleon":(84,86,88,111,101,60), "staraptor":(85,120,70,50,60,100),
    "bibarel":(79,85,60,55,60,71), "luxray":(80,120,79,95,79,70),
    "rampardos":(97,165,60,65,50,58), "bastiodon":(60,52,168,47,138,30),
    "vespiquen":(70,80,102,80,102,40), "floatzel":(85,105,55,85,50,115),
    "gastrodon":(111,83,68,92,82,39), "ambipom":(75,100,66,60,66,115),
    "drifblim":(150,80,44,90,54,80), "lopunny":(65,76,84,54,96,105),
    "mismagius":(60,60,60,105,105,105), "honchkrow":(100,125,52,105,52,71),
    "skuntank":(103,93,67,71,61,84), "bronzong":(67,89,116,79,116,33),
    "spiritomb":(50,92,108,92,108,35), "garchomp":(108,130,95,80,85,102),
    "lucario":(70,110,70,115,70,90), "hippowdon":(108,112,118,68,72,47),
    "drapion":(70,90,110,60,75,95), "toxicroak":(83,106,65,86,65,85),
    "carnivine":(74,100,72,90,72,46), "lumineon":(69,69,76,69,86,91),
    "abomasnow":(90,92,75,92,85,60), "weavile":(70,120,65,45,85,125),
    "magnezone":(70,70,115,130,90,60), "lickilicky":(110,85,95,80,95,50),
    "rhyperior":(115,140,130,55,55,40), "tangrowth":(100,100,125,110,50,50),
    "electivire":(75,123,67,95,85,95), "magmortar":(75,95,67,125,95,83),
    "togekiss":(85,50,95,120,115,80), "yanmega":(86,76,86,116,56,95),
    "leafeon":(65,110,130,60,65,95), "glaceon":(65,60,110,130,95,65),
    "gliscor":(75,95,125,45,75,95), "mamoswine":(110,130,80,70,60,80),
    "porygonz":(85,80,70,135,75,90), "gallade":(68,125,65,65,115,80),
    "probopass":(60,55,145,75,150,40), "dusknoir":(45,100,135,65,135,45),
    "froslass":(70,80,70,80,70,110), "rotom":(50,50,77,95,77,91),
    "uxie":(75,75,130,75,130,95), "mesprit":(80,105,105,105,105,80),
    "azelf":(75,125,70,125,70,115), "dialga":(100,120,120,150,100,90),
    "palkia":(90,120,100,150,120,100), "heatran":(91,90,106,130,106,77),
    "regigigas":(110,160,110,80,110,100), "giratina-altered":(150,100,120,100,120,90),
    "giratina-origin":(150,120,100,120,100,90), "cresselia":(120,70,120,75,130,85),
    "manaphy":(100,100,100,100,100,100), "darkrai":(70,90,90,135,90,125),
    "shaymin-land":(100,100,100,100,100,100), "shaymin-sky":(100,103,75,120,75,127),
    "arceus":(120,120,120,120,120,120),
}

# Common generic coverage moves used for threat estimation (not variant-specific)
_COMMON_MOVES = [
    ("earthquake", "ground", "physical", 100),
    ("ice-beam", "ice", "special", 95),
    ("flamethrower", "fire", "special", 95),
    ("thunderbolt", "electric", "special", 95),
    ("surf", "water", "special", 95),
    ("stone-edge", "rock", "physical", 100),
    ("close-combat", "fighting", "physical", 120),
    ("shadow-ball", "ghost", "special", 80),
    ("crunch", "dark", "physical", 80),
    ("return", "normal", "physical", 102),
]


def _base_to_l50(bs):
    hp, atk, df, spa, spd, spe = bs
    def c(b):
        return ((2 * b + 31) * 50) // 100 + 5
    return {
        "hp": ((2 * hp + 31) * 50) // 100 + 60,
        "atk": c(atk), "def": c(df), "spa": c(spa),
        "spd": c(spd), "spe": c(spe),
    }


def _typing_fallback_stats(types):
    """Rough stats for any Gen 1-4 Pokemon not in the table."""
    hp, atk, df, spa, spd, spe = 80, 80, 80, 80, 80, 80
    adj = {
        "normal": (10,0,0,0,0,0), "fire": (0,0,0,15,0,0),
        "water": (10,0,0,0,10,0), "grass": (0,0,5,10,15,0),
        "electric": (0,0,0,10,0,25), "ice": (0,0,0,15,10,0),
        "fighting": (0,20,5,0,0,5), "poison": (10,0,10,10,10,0),
        "ground": (20,15,15,0,0,0), "flying": (0,5,0,0,0,25),
        "psychic": (0,0,0,20,10,5), "bug": (0,10,10,0,0,5),
        "rock": (10,10,25,0,10,0), "ghost": (0,5,0,15,15,5),
        "dragon": (10,20,5,20,0,10), "dark": (10,15,10,10,5,5),
        "steel": (10,10,30,0,15,0),
    }
    for t in types:
        a = adj.get(t, (0,0,0,0,0,0))
        hp+=a[0]; atk+=a[1]; df+=a[2]; spa+=a[3]; spd+=a[4]; spe+=a[5]
    return _base_to_l50((hp, atk, df, spa, spd, spe))


def _normalize_stats(s):
    if not s:
        return None
    return {
        "hp": s.get("hp") or s.get("max_hp") or 150,
        "atk": s.get("atk") or s.get("attack") or 100,
        "def": s.get("def") or s.get("defense") or 100,
        "spa": s.get("spa") or s.get("sp_atk") or s.get("special_attack") or 100,
        "spd": s.get("spd") or s.get("sp_def") or s.get("special_defense") or 100,
        "spe": s.get("spe") or s.get("speed") or 100,
    }


def _get_opp_stats(opp):
    """State-first, then general Gen 1-4 base stats, then typing fallback."""
    s = _normalize_stats(opp.get("stats"))
    if s:
        return s
    sp = str(opp.get("species", "")).lower().replace(" ", "").replace("-", "")
    bs = _BASE_STATS.get(sp) or _BASE_STATS.get(str(opp.get("species", "")).lower())
    if bs:
        return _base_to_l50(bs)
    return _typing_fallback_stats(opp.get("types", []) or [])


def _get_opp_moves(opp):
    """State-first, else generic STAB + common coverage inference."""
    raw = opp.get("moves")
    if raw:
        out = []
        for m in raw:
            if isinstance(m, dict):
                out.append((
                    str(m.get("identifier", "")).lower(),
                    m.get("type", "normal"),
                    m.get("category", "physical"),
                    m.get("power", 0) or 0,
                ))
        if out:
            return out
    types = opp.get("types", []) or []
    moves = []
    for t in types:
        moves.append((f"{t}-phys", t, "physical", 90))
        moves.append((f"{t}-spec", t, "special", 90))
    moves.extend(_COMMON_MOVES)
    return moves


def _type_eff(move_type, def_types):
    mult = 1.0
    sup, res, imm = _TYPE_CHART.get(move_type, (set(), set(), set()))
    for d in def_types:
        if d in imm:
            return 0.0
        if d in sup:
            mult *= 2.0
        elif d in res:
            mult *= 0.5
    return mult


def _calc_damage(atk_stats, atk_stages, def_stats, def_stages, move, own_types, opp_types, roll=0.925):
    power = move.get("power") or 0
    if power <= 0:
        return 0.0
    m_type = move.get("type", "normal")
    eff = _type_eff(m_type, opp_types)
    if eff <= 0:
        return 0.0
    stab = 1.5 if m_type in own_types else 1.0
    cat = move.get("category", "physical")
    if cat == "physical":
        a = atk_stats.get("atk", 100) * _STAGE_MULT.get(atk_stages.get("attack", 0), 1.0)
        d = def_stats.get("def", 100) * _STAGE_MULT.get(def_stages.get("defense", 0), 1.0)
    else:
        a = atk_stats.get("spa", 100) * _STAGE_MULT.get(atk_stages.get("sp_atk", 0), 1.0)
        d = def_stats.get("spd", 100) * _STAGE_MULT.get(def_stages.get("sp_def", 0), 1.0)
    base = ((22.0) * power * (a / max(d, 1.0))) / 50.0 + 2.0
    return base * stab * eff * roll


def _incoming_threat(opp, def_types, def_stats):
    opp_stats = _get_opp_stats(opp)
    moves = _get_opp_moves(opp)
    zero = {}
    max_dmg = 0.0
    for m_id, m_type, m_cat, pwr in moves:
        fake = {"power": pwr, "type": m_type, "category": m_cat}
        # STAB assumption for opponent too (generic, not variant-specific)
        dmg = _calc_damage(opp_stats, zero, def_stats, zero, fake,
                           [m_type], def_types, roll=0.925)
        if dmg > max_dmg:
            max_dmg = dmg
    return max_dmg


# ---------------------------------------------------------------------------
# [SAC] Pichu-only sacrifice helpers
# ---------------------------------------------------------------------------
def _species_key(mon):
    """Normalised species key: 'pichu', 'feebas', 'slaking', ..."""
    return str(mon.get("species", "")).lower().replace(" ", "").replace("-", "")


def _is_alive(mon):
    """True unless fainted or hp is <= 0 (when hp fields are present)."""
    if not mon:
        return False
    if mon.get("fainted"):
        return False
    chp = mon.get("current_hp")
    if isinstance(chp, (int, float)) and chp <= 0:
        return False
    pct = mon.get("hp_percent")
    if isinstance(pct, (int, float)) and pct <= 0:
        return False
    return True


def _pick_sacrifice_switch(state, switch_actions):
    """[SAC] Return a switch action targeting a living Pichu, or None."""
    bench_map = {b.get("index"): b for b in state.get("bench", []) or []}
    for a in switch_actions:
        mon = bench_map.get(a.get("index"))
        if not mon or not _is_alive(mon):
            continue
        if _species_key(mon) == _SACRIFICE:
            return a
    return None


def _is_sacrifice_active(state):
    """[SAC] True when the active mon is Pichu."""
    return _species_key(state.get("active_pokemon", {}) or {}) == _SACRIFICE


# ---------------------------------------------------------------------------
# Switch selection
# ---------------------------------------------------------------------------
def _pick_best_switch(state, switch_actions):
    bench_map = {b.get("index"): b for b in state.get("bench", []) or []}
    opp = state.get("opponent_active", {}) or {}
    opp_types = opp.get("types", []) or []
    opp_stats = _get_opp_stats(opp)
    opp_stages = opp.get("stat_stages", {}) or {}
    opp_hp_pct = opp.get("hp_percent", 100.0) / 100.0
    opp_hp = max(1.0, opp_stats["hp"] * opp_hp_pct)

    best_action = switch_actions[0]
    best_score = -1e9

    for a in switch_actions:
        mon = bench_map.get(a.get("index"))
        if not mon or mon.get("fainted"):
            continue
        hp_pct = mon.get("hp_percent", 0.0)
        if hp_pct <= 0:
            continue

        stats = _normalize_stats(mon.get("stats")) or {}
        stages = mon.get("stat_stages", {}) or {}
        types = mon.get("types", []) or []

        max_dmg = 0.0
        can_ko = False
        is_faster = (stats.get("spe", 0) * _STAGE_MULT.get(stages.get("speed", 0), 1.0)) > opp_stats["spe"]

        for m in mon.get("moves", []) or []:
            if (m.get("pp") or 0) <= 0:
                continue
            dmg = _calc_damage(stats, stages, opp_stats, opp_stages, m, types, opp_types, roll=0.925)
            if dmg > max_dmg:
                max_dmg = dmg
            if dmg * (0.85 / 0.925) >= opp_hp:
                can_ko = True

        threat = _incoming_threat(opp, types, stats)
        my_hp = mon.get("current_hp") or stats.get("hp", 100)

        score = max_dmg - (threat * 0.8)
        score += 1000.0  # base tier
        if can_ko and is_faster:
            score += 5000.0
        elif can_ko:
            score += 2000.0
        elif is_faster:
            score += 800.0
        if my_hp > threat:
            score += 500.0
        score += hp_pct * 10.0

        if score > best_score:
            best_score = score
            best_action = a

    return best_action


def choose_move(state: dict) -> dict:
    try:
        legal = state.get("legal_actions", []) or []
        if not legal:
            return {"action": "struggle"}

        move_actions = [a for a in legal if a.get("action") == "move"]
        switch_actions = [a for a in legal if a.get("action") == "switch"]

        # [SAC] Forced switch (after a faint): send Pichu in as the pawn.
        if not move_actions:
            if switch_actions:
                sac = _pick_sacrifice_switch(state, switch_actions)
                if sac is not None:
                    return sac
                return _pick_best_switch(state, switch_actions)
            return {"action": "struggle"}

        if any(a.get("action") == "struggle" for a in legal):
            return {"action": "struggle"}

        active = state.get("active_pokemon", {}) or {}
        opp = state.get("opponent_active", {}) or {}
        opp_types = opp.get("types", []) or []
        own_types = active.get("types", []) or []

        my_stats = _normalize_stats(active.get("stats")) or {}
        my_stages = active.get("stat_stages", {}) or {}
        opp_stats = _get_opp_stats(opp)
        opp_stages = opp.get("stat_stages", {}) or {}

        opp_hp_pct = opp.get("hp_percent", 100.0) / 100.0
        opp_hp = max(1.0, opp_stats["hp"] * opp_hp_pct)
        my_cur_hp = active.get("current_hp") or my_stats.get("hp", 100)

        my_spe = my_stats.get("spe", 100) * _STAGE_MULT.get(my_stages.get("speed", 0), 1.0)
        if active.get("status") == "paralysis":
            my_spe *= 0.25
        opp_spe = opp_stats.get("spe", 100) * _STAGE_MULT.get(opp_stages.get("speed", 0), 1.0)
        if opp.get("status") == "paralysis":
            opp_spe *= 0.25
        i_am_faster = my_spe > opp_spe

        moves = active.get("moves", []) or []
        best_move_action = move_actions[0]
        best_score = -1e9
        best_move_dmg = 0.0
        can_ko_opp = False

        for a in move_actions:
            idx = a.get("index", 0)
            if idx >= len(moves):
                continue
            m = moves[idx]
            m_id = str(m.get("identifier", "")).lower()
            if (m.get("pp", 0) or 0) <= 0:
                continue

            acc = (m.get("accuracy") or 100) / 100.0
            prio = _PRIORITY.get(m_id, 0)
            dmg_avg = _calc_damage(my_stats, my_stages, opp_stats, opp_stages, m, own_types, opp_types, roll=0.925)
            dmg_min = dmg_avg * (0.85 / 0.925)
            if dmg_avg > best_move_dmg:
                best_move_dmg = dmg_avg

            exp_dmg = dmg_avg * acc
            guaranteed_ko = (dmg_min >= opp_hp) and (acc >= 0.99)
            likely_ko = (dmg_avg >= opp_hp)
            moves_first = (prio > 0) or (i_am_faster and prio >= 0)

            score = exp_dmg
            if guaranteed_ko:
                can_ko_opp = True
                score += 10000.0
                if moves_first:
                    score += 5000.0
                score += (m.get("pp", 0) or 0) * 0.1
            elif likely_ko:
                can_ko_opp = True
                score += 4000.0 * acc
                if moves_first:
                    score += 2000.0
            else:
                score = exp_dmg / opp_stats["hp"] * 1000.0
                if acc < 0.85:
                    score *= 0.85

            if not i_am_faster and prio > 0 and dmg_avg >= opp_hp:
                can_ko_opp = True
                score += 8000.0

            if score > best_score:
                best_score = score
                best_move_action = a

        # Tactical switch: only when we can't KO and we're in real danger.
        # [SAC] Suppressed while Pichu is active — Pichu stays in and fights
        # until it faints, then the next forced switch brings the real
        # counter in cleanly.
        if not can_ko_opp and switch_actions and not _is_sacrifice_active(state):
            threat = _incoming_threat(opp, own_types, my_stats)
            is_critical_danger = (threat >= my_cur_hp * 0.65) and (best_move_dmg < opp_hp * 0.75)
            if is_critical_danger:
                cand = _pick_best_switch(state, switch_actions)
                bench_map = {b.get("index"): b for b in state.get("bench", []) or []}
                sw = bench_map.get(cand.get("index"))
                if sw:
                    sw_stats = _normalize_stats(sw.get("stats")) or {}
                    sw_threat = _incoming_threat(opp, sw.get("types", []) or [], sw_stats)
                    if sw_threat < threat * 0.6 or sw_threat < sw_stats.get("hp", 100) * 0.4:
                        return cand

        return best_move_action

    except Exception:
        legal = state.get("legal_actions", []) or []
        return legal[0] if legal else {"action": "struggle"}
