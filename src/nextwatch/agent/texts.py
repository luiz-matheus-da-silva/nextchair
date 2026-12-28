# ruff: noqa: E501 - one row per text reads better than wrapped strings.
"""Everything the assistant writes, one row per text: English, Spanish, Portuguese (FR-81).

One table rather than one file per language, so that a text cannot exist in one and be forgotten
in another.
"""

from nextwatch.domain.rules.for_you import Reason
from nextwatch.domain.value_objects.language import Language

# fmt: off
TEXTS: dict[str, tuple[str, str, str]] = {
    "welcome": (
        'I recommend movies and series, and remember what you like.\nTell me what you feel like, such as "a funny series from the 2000s" or "something like Alien".',
        'Recomiendo películas y series, y recuerdo lo que te gusta.\nDime qué te apetece, por ejemplo "una serie divertida de los 2000" o "algo como Alien".',
        'Recomendo filmes e séries, e lembro do que você gosta.\nDiga o que você quer ver, por exemplo "uma série engraçada dos anos 2000" ou "algo como Alien".',
    ),
    "hello": ("Hello!", "¡Hola!", "Olá!"),
    "off_topic": ("I can only help with movies and series.", "Solo puedo ayudar con películas y series.", "Só posso ajudar com filmes e séries."),
    "unclear": ("I am not sure what you meant.", "No estoy seguro de lo que quisiste decir.", "Não entendi bem o que você quis dizer."),
    "ask_taste": (
        "What are you in the mood for? Pick one, or tell me in your own words.",
        "¿Qué te apetece? Elige una opción o cuéntamelo con tus palabras.",
        "O que você está a fim de ver? Escolha uma opção ou diga com suas palavras.",
    ),
    "nothing_left": (
        "I have nothing new that fits. Try changing what you are looking for.",
        "No tengo nada nuevo que encaje. Prueba a cambiar lo que buscas.",
        "Não tenho nada novo que combine. Tente mudar o que está procurando.",
    ),
    "which_title": ("Which title do you mean?", "¿A qué título te refieres?", "De qual título você está falando?"),
    "unknown_title": ("I don't know a title called {name}.", "No conozco ningún título llamado {name}.", "Não conheço nenhum título chamado {name}."),
    "empty_watchlist": ("Your watchlist is empty.", "Tu lista está vacía.", "Sua lista está vazia."),
    "your_watchlist": ("Your watchlist:", "Tu lista:", "Sua lista:"),
    "confirm_erase": (
        "This erases your taste, ratings, watchlist and this conversation's context. It cannot be undone. Erase everything?",
        "Esto borra tus gustos, valoraciones, lista y el contexto de esta conversación. No se puede deshacer. ¿Borrar todo?",
        "Isso apaga seus gostos, avaliações, lista e o contexto desta conversa. Não dá para desfazer. Apagar tudo?",
    ),
    "erased": ("Done. I have erased what I knew about you.", "Listo. He borrado lo que sabía de ti.", "Pronto. Apaguei o que eu sabia sobre você."),
    "kept": ("Nothing was erased.", "No se ha borrado nada.", "Nada foi apagado."),
    "already_known": ("That is already what I have.", "Eso ya lo tengo anotado.", "Isso eu já tenho anotado."),
    "nothing_known": ("I have nothing saved about you yet.", "Todavía no tengo nada guardado sobre ti.", "Ainda não tenho nada salvo sobre você."),
    "about_you": ("This is what I have about you:", "Esto es lo que tengo sobre ti:", "Isto é o que tenho sobre você:"),
    "undone": ("Undone.", "Deshecho.", "Desfeito."),
    "expired": (
        "It has been a while, so I dropped that question. Nothing was erased.",
        "Ha pasado un rato, así que descarté esa pregunta. No se ha borrado nada.",
        "Já faz um tempo, então descartei essa pergunta. Nada foi apagado.",
    ),
    "unavailable": (
        "Sorry, I could not answer just now. Nothing was changed. Please try again.",
        "Lo siento, ahora no he podido responder. No se ha cambiado nada. Inténtalo de nuevo.",
        "Desculpe, não consegui responder agora. Nada foi alterado. Tente novamente.",
    ),
    "after_list": ("Pick a title for details, or tell me what to change.", "Elige un título para ver detalles o dime qué cambiar.", "Escolha um título para ver detalhes ou diga o que mudar."),
    "suggest": ("Here is what I suggest:", "Esto es lo que te sugiero:", "Aqui vão minhas sugestões:"),
    "the service": ("the streaming service", "la plataforma", "a plataforma"),
    "the language": ("the language", "el idioma", "o idioma"),
    "relaxed": (
        "Nothing fits everything, so I set aside {what}. The closest:",
        "Nada cumple todo, así que dejé de lado {what}. Lo más cercano:",
        "Nada atende a tudo, então deixei de lado {what}. O mais próximo:",
    ),
    "the period": ("the period", "la época", "a época"),
    "the people": ("the people", "las personas", "as pessoas"),
    "the genres": ("the genres", "los géneros", "os gêneros"),
    "by": ("By {names}", "De {names}", "De {names}"),
    "with": ("With {names}", "Con {names}", "Com {names}"),
    "movie": ("Movie", "Película", "Filme"),
    "series": ("Series", "Serie", "Série"),
    "rated_liked": ("Recorded: you liked {title}.", "Anotado: te gustó {title}.", "Anotado: você gostou de {title}."),
    "rated_disliked": ("Recorded: not for you: {title}.", "Anotado: no es para ti: {title}.", "Anotado: não é para você: {title}."),
    "rated_seen": ("Recorded: you have seen {title}.", "Anotado: ya viste {title}.", "Anotado: você já viu {title}."),
    "reviewed": ("Reviewed {title}: {stars} of 5 stars.", "Reseña de {title}: {stars} de 5 estrellas.", "Avaliação de {title}: {stars} de 5 estrelas."),
    "you_praised": ("You praised: {what}.", "Destacaste: {what}.", "Você elogiou: {what}."),
    "you_criticised": ("You criticised: {what}.", "Criticaste: {what}.", "Você criticou: {what}."),
    "added": ("Added {title} to your watchlist.", "Añadí {title} a tu lista.", "Adicionei {title} à sua lista."),
    "removed": ("Removed {title} from your watchlist.", "Quité {title} de tu lista.", "Removi {title} da sua lista."),
    "prefers": ("Prefers: {what}", "Prefiere: {what}", "Prefere: {what}"),
    "movies_plural": ("movies", "películas", "filmes"),
    "series_plural": ("series", "series", "séries"),
    "likes": ("Likes: {what}", "Le gusta: {what}", "Gosta de: {what}"),
    "avoids": ("Avoids: {what}", "Evita: {what}", "Evita: {what}"),
    "favourites": ("Favourite people: {what}", "Personas favoritas: {what}", "Pessoas favoritas: {what}"),
    "note": ("Note: {what}", "Nota: {what}", "Observação: {what}"),
    "liked_heading": ("Liked", "Te gustó", "Gostou"),
    "disliked_heading": ("Not for you", "No es para ti", "Não é para você"),
    "seen_heading": ("Seen", "Visto", "Assistido"),
    "noted": ("Noted: {what}.", "Anotado: {what}.", "Anotado: {what}."),
    "you_like": ("you like {what}", "te gusta {what}", "você gosta de {what}"),
    "you_avoid": ("you avoid {what}", "evitas {what}", "você evita {what}"),
    "you_prefer": ("you prefer {what}", "prefieres {what}", "você prefere {what}"),
    "forgotten": ("Forgotten: {what}.", "Olvidado: {what}.", "Esquecido: {what}."),
    "your_kind": ("your preference for movies or series", "tu preferencia entre películas o series", "sua preferência entre filmes ou séries"),
    "your_note": ("your note", "tu nota", "sua observação"),
    "someone": ("someone", "alguien", "alguém"),
    # Options. Typed or tapped, in any language, they are read by code (FR-12).
    "opt_movie": ("Recommend a movie", "Recomienda una película", "Recomendar um filme"),
    "opt_series": ("Recommend a series", "Recomienda una serie", "Recomendar uma série"),
    "opt_watchlist": ("My watchlist", "Mi lista", "Minha lista"),
    "opt_taste": ("What you know about me", "Qué sabes de mí", "O que você sabe sobre mim"),
    "opt_surprise": ("Surprise me", "Sorpréndeme", "Me surpreenda"),
    "opt_yes_erase": ("Yes, erase everything", "Sí, borrar todo", "Sim, apagar tudo"),
    "opt_keep": ("Keep it", "Conservar", "Manter"),
    "opt_more": ("Something else", "Otra cosa", "Outra coisa"),
    "opt_undo": ("Undo", "Deshacer", "Desfazer"),
    "opt_unwatch": ("Remove from watchlist", "Quitar de mi lista", "Remover da lista"),
    "opt_watch": ("Add to watchlist", "Añadir a mi lista", "Adicionar à lista"),
    "opt_liked": ("I liked it", "Me gustó", "Gostei"),
    "opt_seen": ("I have seen it", "Ya la vi", "Já vi"),
    "opt_disliked": ("Not for me", "No es para mí", "Não é para mim"),
    "opt_similar": ("More like this", "Más como esto", "Mais como este"),
    # Reasons on the pages (FR-62).
    "because_stars": ("Because you gave {title} {stars} stars", "Porque diste {stars} estrellas a {title}", "Porque você deu {stars} estrelas para {title}"),
    "because_liked": ("Because you liked {title}", "Porque te gustó {title}", "Porque você gostou de {title}"),
    "because_genre": ("Because you like {genre}", "Porque te gusta {genre}", "Porque você gosta de {genre}"),
    "because_people": ("Because it matches your favourite people", "Porque coincide con tus personas favoritas", "Porque combina com suas pessoas favoritas"),
    # Headings of the home page.
    "row_picked": ("Picked for you", "Elegidos para ti", "Escolhidos para você"),
    "row_watchlist": ("Your watchlist", "Tu lista", "Sua lista"),
    "row_movies": ("Popular movies", "Películas populares", "Filmes populares"),
    "row_series": ("Popular series", "Series populares", "Séries populares"),
}

GENRES: dict[str, tuple[str, str, str]] = {
    "action": ("action", "acción", "ação"),
    "adventure": ("adventure", "aventura", "aventura"),
    "animation": ("animation", "animación", "animação"),
    "biography": ("biography", "biografía", "biografia"),
    "comedy": ("comedy", "comedia", "comédia"),
    "crime": ("crime", "crimen", "crime"),
    "documentary": ("documentary", "documental", "documentário"),
    "drama": ("drama", "drama", "drama"),
    "family": ("family", "familiar", "família"),
    "fantasy": ("fantasy", "fantasía", "fantasia"),
    "history": ("history", "historia", "história"),
    "horror": ("horror", "terror", "terror"),
    "musical": ("musical", "musical", "musical"),
    "mystery": ("mystery", "misterio", "mistério"),
    "romance": ("romance", "romance", "romance"),
    "science fiction": ("science fiction", "ciencia ficción", "ficção científica"),
    "sport": ("sport", "deporte", "esporte"),
    "thriller": ("thriller", "suspense", "suspense"),
    "war": ("war", "guerra", "guerra"),
    "western": ("western", "wéstern", "faroeste"),
}
# fmt: on

COLUMN = {Language.EN: 0, Language.ES: 1, Language.PT: 2}


def text(key: str, language: Language, **values: object) -> str:
    return TEXTS[key][COLUMN[language]].format(**values)


def genre(name: str, language: Language) -> str:
    # A genre the table does not know yet is shown as it is, not as an error.
    return GENRES[name][COLUMN[language]] if name in GENRES else name


def reason(why: Reason, language: Language) -> str:
    if why.kind == "genre":
        return text("because_genre", language, genre=genre(why.genre, language))
    if why.title is None:
        return text("because_people", language)
    title = why.title.name_in(language)
    if why.stars:
        return text("because_stars", language, title=title, stars=why.stars)
    return text("because_liked", language, title=title)
