"""Split documents into chunks of at most a given number of tokens."""

import tiktoken

ENC = tiktoken.get_encoding("o200k_base")
SEPARATORS = ("\n\n", "\n", ". ", " ")


def n_tokens(text: str) -> int:
    return len(ENC.encode_ordinary(text))


def normalize(text: str) -> str:
    """Turn escaped newlines into real ones when a document has more of them than real ones."""
    if text.count("\\n") > text.count("\n"):
        text = text.replace("\\n", "\n")
    return text


def split_text(text: str, max_tokens: int, separators: tuple[str, ...] = SEPARATORS) -> list[str]:
    """Cut on the coarsest separator that works, then merge neighbours while they fit."""
    if n_tokens(text) <= max_tokens:
        return [text] if text.strip() else []
    if not separators:
        tokens = ENC.encode_ordinary(text)
        return [ENC.decode(tokens[i : i + max_tokens]) for i in range(0, len(tokens), max_tokens)]

    sep, finer = separators[0], separators[1:]
    pieces = [p for part in text.split(sep) for p in split_text(part, max_tokens, finer)]

    chunks, current, size = [], "", 0
    sep_size = n_tokens(sep)
    for piece in pieces:
        piece_size = n_tokens(piece)
        if current and size + sep_size + piece_size <= max_tokens:
            current, size = current + sep + piece, size + sep_size + piece_size
        else:
            if current:
                chunks.append(current)
            current, size = piece, piece_size
    if current:
        chunks.append(current)
    return chunks
