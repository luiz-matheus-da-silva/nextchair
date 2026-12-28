"""Requests by subject or mood, and titles that answer them (NFR-11).

The answers were chosen from knowledge of the films before any search was run, and not from their
keywords, so that they do not favour one way of searching. They are not every right answer: recall
here compares two rankings, it does not grade one on its own.
"""

CASES: list[tuple[str, list[str]]] = [
    (
        "a film about loneliness in space",
        ["Moon", "Gravity", "Interstellar", "The Martian", "2001: A Space Odyssey", "Solaris"],
    ),
    (
        "um filme sobre viagem no tempo",
        ["Back to the Future", "The Terminator", "Interstellar", "Looper", "Groundhog Day"],
    ),
    (
        "something about artificial intelligence turning against people",
        ["The Terminator", "Ex Machina", "2001: A Space Odyssey", "The Matrix", "I, Robot"],
    ),
    (
        "quero algo sobre sonhos e o que é real",
        ["Inception", "The Matrix", "Paprika", "Total Recall", "Mulholland Drive"],
    ),
    (
        "a story about losing your memory",
        ["Memento", "Eternal Sunshine of the Spotless Mind", "Finding Dory", "Total Recall"],
    ),
    (
        "um filme sobre um assalto muito bem planejado",
        ["Ocean's Eleven", "Heat", "The Italian Job", "Inside Man", "Reservoir Dogs"],
    ),
    (
        "surviving alone against nature",
        ["Cast Away", "The Revenant", "Life of Pi", "127 Hours", "The Martian"],
    ),
    (
        "algo sobre a máfia e lealdade em família",
        ["The Godfather", "Goodfellas", "The Irishman", "The Sopranos", "Casino"],
    ),
    (
        "a teacher who changes the lives of students",
        ["Dead Poets Society", "Good Will Hunting", "School of Rock", "Whiplash"],
    ),
    (
        "uma história sobre luto e seguir em frente",
        ["Up", "Manchester by the Sea", "Coco", "Big Hero 6", "Arrival"],
    ),
    (
        "people trapped in a game where they can die",
        ["Squid Game", "The Hunger Games", "Saw", "Cube", "Alice in Borderland"],
    ),
    (
        "um mundo depois do apocalipse",
        ["Mad Max: Fury Road", "WALL-E", "The Walking Dead", "The Road", "I Am Legend"],
    ),
    (
        "something slow and melancholic about love that did not last",
        ["La La Land", "Eternal Sunshine of the Spotless Mind", "Her", "Brokeback Mountain"],
    ),
    (
        "algo leve e reconfortante sobre amizade",
        ["Toy Story", "Friends", "Paddington", "The Intouchables", "Monsters, Inc."],
    ),
    (
        "a tense film set almost entirely in one place",
        ["12 Angry Men", "Rear Window", "Buried", "Phone Booth", "Panic Room"],
    ),
    (
        "rags to riches and the price of ambition",
        ["The Wolf of Wall Street", "Scarface", "There Will Be Blood", "The Social Network"],
    ),
    (
        "um professor que vira criminoso",
        ["Breaking Bad", "Money Heist"],
    ),
    (
        "children facing something supernatural in a small town",
        ["Stranger Things", "It", "Super 8", "Dark", "Coraline"],
    ),
    (
        "a fight against racism",
        ["Green Book", "12 Years a Slave", "Django Unchained", "BlacKkKlansman", "The Help"],
    ),
    (
        "vida dentro de uma prisão",
        ["The Shawshank Redemption", "The Green Mile", "Prison Break", "Orange Is the New Black"],
    ),
]
