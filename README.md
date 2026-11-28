# Cynthia's Gauntlet Submission

This repository contains my submission for **Cynthia's Gauntlet**, a Pokémon data science hackathon organized by Custodia × WiTS for IIT Madras students. The goal is to create a team of six Pokémon that earns the best win rate against Cynthia's scripted opponent in a deterministic, Gen 4, 6v6 singles battle simulator.

## Submission Files

- `team.json` — the six-Pokémon team and the four moves known by each Pokémon.
- `policy.py` — the battle policy used to choose moves and switches on every turn.

The policy is optional in the overall challenge, but this submission includes one. It receives the current battle state and returns an action from `state["legal_actions"]`.

## Team

The team consists of:

| Pokémon | Moves |
| --- | --- |
| Slaking | Earthquake, Ice Punch, Thunder Punch, Shadow Claw |
| Hariyama | Earthquake, Ice Punch, Thunder Punch, Vacuum Wave |
| Ludicolo | Surf, Ice Beam, Giga Drain, Drain Punch |
| Gliscor | Earthquake, X-Scissor, Ice Fang, Aerial Ace |
| Feebas | Blizzard, Surf, Secret Power, Dragon Breath |
| Pichu | Thunder, Iron Tail, Signal Beam, Headbutt |

The team uses a balance of physical, special, priority, coverage, and switching options:

- **Slaking** provides high physical attack and broad neutral coverage.
- **Hariyama** provides a physical Fighting-type presence and priority with Vacuum Wave.
- **Ludicolo** combines Water/Grass special damage with Drain Punch and Ice coverage.
- **Gliscor** is a bulkier Ground/Flying alternative with varied coverage.
- **Feebas** supplies Ice, Water, Normal, and Dragon coverage.
- **Pichu** is reserved primarily as a sacrificial Pokémon by the policy.

The team is intended to follow the hackathon's submitted-team format: exactly six distinct Pokémon and exactly four moves per Pokémon.

## Battle Policy

`choose_move(state)` is the entry point used by the simulator. It returns a dictionary containing a legal action, for example a move action or a switch action. The policy is designed to fail safely: if an exception occurs or no useful action is available, it returns the first legal action or Struggle where applicable.

### 1. Gen 1-4 type matchup

The policy includes a Gen 4 type chart and calculates type effectiveness for each move. It has no Fairy type and does not learn any information from hidden Cynthia variants.

### 2. Damage estimation

For each available move, the policy estimates damage using:

- the active Pokémon's attack or special attack;
- the opposing Pokémon's defense or special defense;
- attack and defense stat stages;
- move power and category;
- STAB;
- type effectiveness;
- move accuracy;
- a fixed damage roll.

The estimated minimum damage is also checked so the policy can distinguish guaranteed knockouts from likely knockouts.

### 3. Move selection

When the active Pokémon can act, the policy ranks legal move actions by expected damage and accuracy:

- guaranteed KO moves receive the largest bonus;
- likely KO moves receive a smaller bonus;
- faster Pokémon and priority moves receive extra credit for securing a knockout first;
- low-accuracy moves are penalized;
- otherwise, damage is normalized and used as the main scoring value.

The policy is score-based rather than hard-coded to Cynthia's public team or move set.

### 4. Switch selection

Switching is limited and conservative. It is considered only when the active Pokémon cannot KO the opponent and the matchup appears to put it in real danger.

A bench switch is scored by:

- damage it could deal;
- whether it can KO the opponent;
- incoming damage from the opposing Pokémon;
- speed;
- remaining HP;
- and the expected survival advantage.

The policy chooses a switch only if the candidate appears to reduce the incoming threat substantially.

### 5. Pichu sacrifice strategy

Pichu is a deliberate sacrificial Pokémon. After a Pokémon faints, the policy first attempts to send Pichu onto the field if Pichu is alive. While Pichu is active, tactical switching is suppressed, so Pichu attacks or stays in until it faints.

On the next forced switch, the policy brings in the strongest bench matchup. This is intended to prevent a key counter from absorbing the sacrifice turn.

### 6. General opponent inference

The policy primarily uses battle-state information. If public opponent stats or moves are missing, it falls back to:

- Level 50 conversions from a public Gen 1-4 base-stat table;
- typing-based estimated stats for unknown Pokémon;
- generic STAB and coverage move inference.

These fallbacks are general Pokédex information, not team-specific knowledge of Cynthia's hidden variants.

## Limits and Safety

The policy follows the submission constraints as follows:

- no network access or external processes;
- no sleep, I/O, or blocking operations;
- it completes in the available time budget for each turn;
- it only uses the battle state supplied to `choose_move`;
- it chooses only from the simulator's legal actions;
- exceptions are handled within `choose_move` so the simulator can continue with a legal fallback.

## Evaluation Context

Teams are evaluated by win rate, not code quality or a written report. The final score is based on 100 battles across hidden seeds and the three Cynthia variants. The 200-turn limit is a loss, and ties are broken by the average number of turns in won battles.

For the official rules, submission deadline, team legality, and prize structure, refer to the supplied `RulebookGng.pdf`.

