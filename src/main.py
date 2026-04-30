"""
AI Meta-Tag Generator - Main Entry Point
Automated SEO Metadata Creation for Large-Scale Websites
"""

import argparse
import json
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from extractor import ContentExtractor
from generator import MetaGenerator
from validator import MetaValidator
from utils import load_config, setup_logging, print_banner, save_results

logger = setup_logging()


def process_single_page(args, generator, validator, config):
    """Process a single HTML file or URL."""
    extractor = ContentExtractor()

    if args.url:
        logger.info(f"Fetching URL: {args.url}")
        html = extractor.fetch_url(args.url)
        url = args.url
    elif args.file:
        logger.info(f"Reading file: {args.file}")
        with open(args.file, "r", encoding="utf-8") as f:
            html = f.read()
        url = args.file
    else:
        print("❌ Provide --url or --file for single mode.")
        sys.exit(1)

    h1, content = extractor.extract_content(html)
    logger.info(f"Extracted H1: {h1[:60]}...")

    meta = generator.generate(h1, content, keyword=args.keyword)
    validation = validator.validate(meta)

    print("\n" + "="*60)
    print(f"  URL        : {url}")
    print(f"  Meta Title : {meta['title']}")
    print(f"  Description: {meta['description']}")
    print(f"  Keywords   : {', '.join(meta.get('keywords', []))}")
    print(f"  Title chars: {len(meta['title'])} {'✅' if validation['title_ok'] else '⚠️'}")
    print(f"  Desc chars : {len(meta['description'])} {'✅' if validation['description_ok'] else '⚠️'}")
    print("="*60 + "\n")

    return [{"url": url, **meta, "validation": validation}]


def process_bulk(args, generator, validator, config):
    """Process multiple pages from a CSV file."""
    import pandas as pd
    import time

    extractor = ContentExtractor()

    if not args.input:
        print("❌ Provide --input CSV file for bulk mode.")
        sys.exit(1)

    logger.info(f"Loading CSV: {args.input}")
    df = pd.read_csv(args.input)

    required_cols = {"url", "h1", "content"}
    if not required_cols.issubset(set(df.columns.str.lower())):
        print(f"❌ CSV must have columns: {required_cols}")
        sys.exit(1)

    df.columns = df.columns.str.lower()
    results = []
    total = len(df)

    print(f"\n🚀 Processing {total} pages...\n")

    for i, row in df.iterrows():
        url = str(row.get("url", ""))
        h1 = str(row.get("h1", ""))
        content = str(row.get("content", ""))
        keyword = str(row.get("keyword", "")) if "keyword" in df.columns else ""

        print(f"  [{i+1}/{total}] {url[:60]}...")

        try:
            meta = generator.generate(h1, content, keyword=keyword)
            validation = validator.validate(meta)
            results.append({
                "url": url,
                "h1": h1,
                **meta,
                "validation": validation,
                "status": "success"
            })
            print(f"         ✅ Title: {meta['title'][:50]}...")
        except Exception as e:
            logger.error(f"Failed for {url}: {e}")
            results.append({
                "url": url, "h1": h1,
                "title": "", "description": "",
                "keywords": [], "validation": {},
                "status": "error", "error": str(e)
            })
            print(f"         ❌ Error: {e}")

        delay = config.get("bulk_delay_ms", 800) / 1000
        if i < total - 1:
            time.sleep(delay)

    success = sum(1 for r in results if r["status"] == "success")
    print(f"\n✅ Done! {success}/{total} pages processed successfully.\n")
    return results


def main():
    print_banner()

    parser = argparse.ArgumentParser(
        description="AI Meta-Tag Generator - Automated SEO Metadata Creation"
    )
    parser.add_argument(
        "mode", choices=["single", "bulk"],
        help="Processing mode: single page or bulk CSV"
    )
    parser.add_argument("--url", help="URL to process (single mode)")
    parser.add_argument("--file", help="HTML file to process (single mode)")
    parser.add_argument("--input", "-i", help="Input CSV file (bulk mode)")
    parser.add_argument("--output", "-o", help="Output file (CSV or JSON)", default="output_meta.csv")
    parser.add_argument("--keyword", "-k", help="Target keyword (single mode)")
    parser.add_argument("--config", "-c", help="Config file path", default="config/settings.json")
    parser.add_argument("--format", choices=["csv", "json", "both"], default="csv", help="Output format")

    args = parser.parse_args()

    # Load config
    config = load_config(args.config)

    # Init generator and validator
    generator = MetaGenerator(config)
    validator = MetaValidator(config)

    # Run processing
    if args.mode == "single":
        results = process_single_page(args, generator, validator, config)
    else:
        results = process_bulk(args, generator, validator, config)

    # Save output
    output_path = args.output or config.get("output_file", "data/output_meta.csv")
    save_results(results, output_path, args.format)
    print(f"💾 Results saved to: {output_path}\n")


if __name__ == "__main__":
    main()
