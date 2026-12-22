"""Optional offline OPUS-MT interpreter. Only the explicit installer uses the network."""

import hashlib
import os
import re
import shutil
import tempfile
from pathlib import Path
from threading import Lock
from urllib.request import urlopen

REVISION = "dbd1c7e758f213f8b7ab07d4b4d7460d6f23b271"
URL = f"https://huggingface.co/Zoowr/opus-mt-tc-big-zle-de-ct2-int8/resolve/{REVISION}/"
ARTIFACTS = {
    "LICENSE": "9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411",
    "config.json": "72901fbd8abd89fb5cf4a388f26fc681f5c4c58a1e1a88b30b879f107270e7ee",
    "source.spm": "ce6c0b9887274cbaef5320aec5db60c5afab66f983723ac4051aa68523f9032f",
    "target.spm": "7c23b510033f9329f8f2c6200a5c8f2cedc03133690dbde920c0f4f14e6a8bda",
    "shared_vocabulary.json": "25810b61ad99505a8dc1ddfc8ad0fd80c06e248250fc3417d8cd68be245ae18e",
    "model.bin": "e9468448e61f8ceb2ab819dc0c0cc2a235febc22d5fb3804e3d86c16b6873227",
}
CACHE = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".cache")
DIRECTORY = Path(
    os.environ.get("DH_TRANSLATOR_DIR") or CACHE / "DealHunterAI" / "models" / "zle-de"
)
_lock = Lock()
_engine = None


def verified(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == ARTIFACTS[path.name]


def install():
    DIRECTORY.mkdir(parents=True, exist_ok=True)
    for name in ARTIFACTS:
        target = DIRECTORY / name
        if verified(target):
            continue
        print("Downloading OPUS-MT", name, flush=True)
        with tempfile.TemporaryDirectory(dir=DIRECTORY) as folder:
            temp = Path(folder) / name
            with urlopen(URL + name, timeout=60) as response, temp.open("wb") as stream:
                shutil.copyfileobj(response, stream)
            if not verified(temp):
                raise ValueError(f"Unexpected digest for {name}")
            temp.replace(target)
    print("OPUS-MT installed. Restart DealHunter to use the model.")


def _load():
    if not all(verified(DIRECTORY / name) for name in ARTIFACTS):
        return False
    import ctranslate2
    import sentencepiece

    def tokenizer(name):
        return sentencepiece.SentencePieceProcessor(model_proto=(DIRECTORY / name).read_bytes())

    return (
        ctranslate2.Translator(str(DIRECTORY), device="cpu", compute_type="int8", intra_threads=2),
        tokenizer("source.spm"),
        tokenizer("target.spm"),
    )


def german(phrase: str) -> str | None:
    """Translate a short query locally. Never accept a URL or return one as a keyword."""
    global _engine
    if not (1 <= len(phrase) <= 120 and re.fullmatch(r"[\w .,+/()'-]+", phrase)):
        return None
    if not re.search("[а-яё]", phrase, re.I) or "www." in phrase.casefold():
        return None
    with _lock:
        try:
            if _engine is None:
                _engine = _load()
            if not _engine:
                return None
            model, src, dst = _engine
            tokens = src.encode(phrase[0].upper() + phrase[1:], out_type=str) + ["</s>"]
            prediction = model.translate_batch(
                [tokens], beam_size=3, max_decoding_length=36, no_repeat_ngram_size=3
            )[0]
            text = dst.decode(prediction.hypotheses[0]).strip(" .,!?-")
        except (ImportError, OSError, RuntimeError, ValueError):
            _engine = False
            return None
    if not re.fullmatch(r"[a-zA-ZäöüÄÖÜß0-9 .,+/()'-]{2,100}", text):
        return None
    return text if re.search("[A-Za-z]", text) else None


if __name__ == "__main__":
    import sys

    try:
        install()
    except (OSError, ValueError):
        if "--optional" not in sys.argv:
            raise
        print("Model unavailable. Local product synonyms remain available.")
