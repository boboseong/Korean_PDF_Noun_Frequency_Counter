"""Command line entry point for the Korean PDF noun frequency counter."""
from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any, Dict, List

import yaml

from counting.aggregator import CountingState
from extractors.pdfminer_extractor import PDFMinerExtractor
from io.csv_writer import write_word_counts
from io.filename_map import assign_safe_names, save_filename_map
from nlp.compound import extract_nouns_and_compounds
from nlp.tokenize_mecab import TokenizerConfig, create_tokenizer
from text.normalize import NormalizationConfig, Normalizer

DEFAULT_CONFIG = Path("config.yaml")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Korean PDF noun frequency counter")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="Path to config file")
    parser.add_argument("--input", type=Path, help="Override input directory", default=None)
    parser.add_argument("--output", type=Path, help="Override output CSV path", default=None)
    parser.add_argument(
        "--parallel", type=str, help="Override parallelism setting", default=None
    )
    parser.add_argument(
        "--tokenizer", type=str, help="Override tokenizer selection", default=None
    )
    return parser.parse_args()


def load_config(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def apply_overrides(config: Dict[str, Any], args: argparse.Namespace) -> Dict[str, Any]:
    cfg = config.copy()
    cfg.setdefault("io", {})
    cfg.setdefault("korean", {})
    cfg.setdefault("logging", {})
    cfg.setdefault("performance", {})

    if args.input is not None:
        cfg["io"]["input_dir"] = str(args.input)
    if args.output is not None:
        cfg.setdefault("io", {})["output_csv"] = str(args.output)
    if args.parallel is not None:
        cfg["performance"]["parallelism"] = args.parallel
    if args.tokenizer is not None:
        cfg["korean"]["tokenizer"] = args.tokenizer
    return cfg


def setup_logging(config: Dict[str, Any]) -> None:
    log_config = config.get("logging", {})
    level_name = log_config.get("level", "INFO")
    level = getattr(logging, level_name.upper(), logging.INFO)
    log_file = Path(log_config.get("log_file", "out/run.log"))
    log_file.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    handlers: List[logging.Handler] = []

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    handlers.append(file_handler)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    handlers.append(console_handler)

    logging.basicConfig(level=level, handlers=handlers)


def ensure_config_defaults(config: Dict[str, Any]) -> Dict[str, Any]:
    cfg = config.copy()
    cfg.setdefault("io", {})
    cfg.setdefault("pdf", {})
    cfg.setdefault("normalize", {})
    cfg.setdefault("korean", {})
    cfg.setdefault("counting", {})
    cfg.setdefault("logging", {})

    io_cfg = cfg["io"]
    io_cfg.setdefault("input_dir", "./pdfs")
    io_cfg.setdefault("output_csv", "./out/word_counts.csv")
    io_cfg.setdefault("save_filename_map_json", "./out/filenames.json")
    io_cfg.setdefault("filename_column_sanitize", True)

    pdf_cfg = cfg["pdf"]
    pdf_cfg.setdefault("skip_encrypted", True)

    normalize_cfg = cfg["normalize"]
    normalize_cfg.setdefault("unicode", "NFKC")
    normalize_cfg.setdefault("lowercase_english", True)
    normalize_cfg.setdefault("remove_punct", True)
    normalize_cfg.setdefault("collapse_spaces", True)
    normalize_cfg.setdefault("exclude_numeric_only", True)
    normalize_cfg.setdefault("include_mixed_alnum", True)

    korean_cfg = cfg["korean"]
    korean_cfg.setdefault("tokenizer", "mecab")
    korean_cfg.setdefault("include_pos", ["NNG", "NNP"])
    korean_cfg.setdefault("exclude_pos", ["NNB", "NR", "XSN"])
    korean_cfg.setdefault("compound_max_len", 3)

    counting_cfg = cfg["counting"]
    counting_cfg.setdefault("sort_by", ["빈도:desc", "출현문서수:desc", "단어:asc"])

    logging_cfg = cfg["logging"]
    logging_cfg.setdefault("log_file", "./out/run.log")
    logging_cfg.setdefault("level", "INFO")

    return cfg


def collect_pdf_files(input_dir: Path) -> List[Path]:
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory does not exist: {input_dir}")
    files = [p for p in sorted(input_dir.rglob("*.pdf")) if p.is_file()]
    return files


def main() -> None:
    args = parse_args()
    config_data = load_config(args.config)
    config_data = apply_overrides(config_data, args)
    config = ensure_config_defaults(config_data)

    setup_logging(config)
    logger = logging.getLogger("noun-frequency")

    input_dir = Path(config["io"]["input_dir"]).expanduser()
    output_csv = Path(config["io"]["output_csv"]).expanduser()
    filename_json = Path(config["io"].get("save_filename_map_json", "./out/filenames.json")).expanduser()

    pdf_files = collect_pdf_files(input_dir)
    if not pdf_files:
        logger.warning("No PDF files found in %s", input_dir)

    sanitize_columns = bool(config["io"].get("filename_column_sanitize", True))
    if sanitize_columns:
        filename_map, path_to_safe = assign_safe_names(pdf_files)
    else:
        filename_map = {}
        path_to_safe = {}
        duplicate_counter: Dict[str, int] = {}
        for path in pdf_files:
            original = path.stem
            count = duplicate_counter.get(original, 0)
            if count == 0:
                safe = original
            else:
                safe = f"{original}_{count + 1}"
            duplicate_counter[original] = count + 1
            filename_map[safe] = original
            path_to_safe[path] = safe

    extractor = PDFMinerExtractor(skip_encrypted=config["pdf"].get("skip_encrypted", True))

    normalization_cfg = NormalizationConfig(
        unicode_form=config["normalize"].get("unicode", "NFKC"),
        lowercase_english=config["normalize"].get("lowercase_english", True),
        remove_punctuation=config["normalize"].get("remove_punct", True),
        collapse_spaces=config["normalize"].get("collapse_spaces", True),
        exclude_numeric_only=config["normalize"].get("exclude_numeric_only", True),
        include_mixed_alnum=config["normalize"].get("include_mixed_alnum", True),
    )
    normalizer = Normalizer(normalization_cfg)

    tokenizer_config = TokenizerConfig(
        name=config["korean"].get("tokenizer", "mecab"),
        include_pos=config["korean"].get("include_pos", ["NNG", "NNP"]),
        exclude_pos=config["korean"].get("exclude_pos", ["NNB", "NR", "XSN"]),
    )
    tokenizer = create_tokenizer(tokenizer_config)

    compound_max_len = int(config["korean"].get("compound_max_len", 3))
    make_compounds = bool(config["korean"].get("make_compound_nouns", True))

    counting_state = CountingState()

    for pdf_path in pdf_files:
        logger.info("Processing %s", pdf_path)
        text = extractor.extract(pdf_path)
        if text is None:
            continue
        normalized_text = normalizer.normalize_text(text)
        tokens = tokenizer.tokenize(normalized_text)
        singles, compounds = extract_nouns_and_compounds(
            tokens,
            include_pos=tokenizer_config.include_pos,
            exclude_pos=tokenizer_config.exclude_pos,
            max_len=compound_max_len,
        )
        noun_tokens = singles + (compounds if make_compounds else [])
        all_tokens = normalizer.filter_tokens(noun_tokens)
        safe_name = path_to_safe.get(pdf_path, pdf_path.stem)
        counting_state.add_document(safe_name, all_tokens)

    document_frequency = counting_state.document_frequency()
    write_word_counts(
        output_csv,
        counting_state.corpus_counter,
        document_frequency,
        counting_state.document_counters,
        list(counting_state.document_counters.keys()),
        config["counting"].get("sort_by", ["빈도:desc", "출현문서수:desc", "단어:asc"]),
    )
    save_filename_map(filename_map, filename_json)

    logger.info(
        "Processed %d documents with %d unique tokens",
        len(counting_state.document_counters),
        len(counting_state.corpus_counter),
    )


if __name__ == "__main__":
    main()
