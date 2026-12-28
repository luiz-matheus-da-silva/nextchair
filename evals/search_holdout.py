"""Requests kept aside: never used to choose the model, the weight or the text (NFR-11).

Written before the first measurement with vectors. Looking at these results and then tuning
again would make them worthless as a check.
"""

CASES: list[tuple[str, list[str]]] = [
    (
        "um filme sobre vingança",
        ["Kill Bill: Volume 1", "Gladiator", "Oldboy", "John Wick", "Django Unchained"],
    ),
    (
        "a story about a serial killer being hunted",
        ["Se7en", "The Silence of the Lambs", "Zodiac", "Dexter", "Mindhunter"],
    ),
    (
        "algo sobre corrida espacial e astronautas",
        ["Apollo 13", "The Right Stuff", "First Man", "Hidden Figures", "For All Mankind"],
    ),
    (
        "a fake identity that starts to fall apart",
        ["Catch Me If You Can", "The Talented Mr. Ripley", "Mad Men", "The Departed"],
    ),
    (
        "uma série sobre advogados e tribunais",
        ["Suits", "Better Call Saul", "The Good Wife", "Boston Legal", "Ally McBeal"],
    ),
    (
        "an underdog who wins against all odds",
        ["Rocky", "Slumdog Millionaire", "Ford v Ferrari", "Moneyball", "The Karate Kid"],
    ),
    (
        "um filme sobre vampiros apaixonados",
        [
            "Twilight",
            "Let the Right One In",
            "Interview with the Vampire",
            "Only Lovers Left Alive",
        ],
    ),
    (
        "something about hackers and a virtual world",
        ["The Matrix", "Ready Player One", "Mr. Robot", "Tron", "Hackers"],
    ),
    (
        "guerra vista pelos olhos dos soldados",
        ["Saving Private Ryan", "Dunkirk", "1917", "Full Metal Jacket", "Band of Brothers"],
    ),
    (
        "a haunted house and a family in danger",
        ["The Conjuring", "The Shining", "Poltergeist", "The Haunting of Hill House", "Insidious"],
    ),
]
