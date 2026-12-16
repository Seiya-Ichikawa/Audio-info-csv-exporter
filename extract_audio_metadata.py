#!/usr/bin/env python3
"""Read-only audio metadata inventory. Requires: pip install mutagen"""
import argparse
import csv
import hashlib
import os
import stat
import sys
from pathlib import Path

from mutagen import File as AudioFile

EXTENSIONS = {'.mp3', '.wav', '.ogg', '.flac', '.m4a', '.mp4', '.aac', '.aif', '.aiff', '.wma'}
SUMMARY_FIELDS = [
    'relative_path', 'file_name', 'extension', 'size_bytes', 'sha256',
    'duration_seconds', 'bitrate_bps', 'sample_rate_hz', 'channels',
    'audio_type', 'title', 'artist', 'album', 'composer', 'copyright',
    'publisher', 'isrc', 'status', 'error'
]
DETAIL_FIELDS = ['relative_path', 'sha256', 'tag_key', 'tag_value']
# Different container formats use different names for equivalent fields.
ALIASES = {
    'title': ['TIT2', 'title', '\xa9nam', 'WM/Title'],
    'artist': ['TPE1', 'artist', '\xa9ART', 'WM/Author'],
    'album': ['TALB', 'album', '\xa9alb', 'WM/AlbumTitle'],
    'composer': ['TCOM', 'composer', '\xa9wrt', 'WM/Composer'],
    'copyright': ['TCOP', 'copyright', 'copyrightnotice', 'cprt', '\xa9cpy', 'WM/Copyright'],
    'publisher': ['TPUB', 'publisher', 'organization', 'WM/Publisher'],
    'isrc': ['TSRC', 'isrc', '----:com.apple.iTunes:ISRC', 'WM/ISRC'],
}


def csv_cell(value):
    """Stop spreadsheet apps treating untrusted text as a formula."""
    if isinstance(value, str):
        stripped = value.lstrip(' \t\r')
        if stripped[:1] in ('=', '+', '-', '@'):
            return "'" + value
    return value


def is_unfollowed_link(path):
    """Symlinks and directory junctions. Other reparse points, such as cloud files, stay."""
    try:
        if path.is_symlink():
            return True
        tag = getattr(path.lstat(), 'st_reparse_tag', None)
    except OSError:
        return False
    mount = getattr(stat, 'IO_REPARSE_TAG_MOUNT_POINT', None)
    return bool(tag and mount and tag == mount)


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def text_value(value):
    """Make tag values safe for CSV, without dumping embedded artwork/binary data."""
    if isinstance(value, (bytes, bytearray)):
        try:
            return bytes(value).decode('utf-8')
        except UnicodeDecodeError:
            return f'[binary data: {len(value)} bytes]'
    if isinstance(value, (list, tuple)):
        return '; '.join(text_value(item) for item in value)
    # ID3 frames expose their actual textual payload in .text or .url.
    if hasattr(value, 'text'):
        return text_value(value.text)
    if hasattr(value, 'url'):
        return str(value.url)
    if hasattr(value, 'data') and isinstance(value.data, bytes):
        return f'[binary data: {len(value.data)} bytes]'
    if hasattr(value, 'mime') and hasattr(value, 'data'):
        return f'[embedded media: {value.mime}]'
    return str(value)


def extract_tags(audio):
    if audio is None or audio.tags is None:
        return []
    result = []
    for key, value in audio.tags.items():
        result.append((str(key), text_value(value)))
    return result


def find_alias(tags, aliases):
    for alias in aliases:
        for key, value in tags:
            # ID3 TXXX keys may carry a suffix; exact names take priority.
            if key.casefold() == alias.casefold():
                return value
    return ''


def inspect_file(path, root):
    relative = path.relative_to(root).as_posix()
    row = {name: '' for name in SUMMARY_FIELDS}
    row.update(relative_path=relative, file_name=path.name, extension=path.suffix.lower())
    details = []
    errors = []
    if is_unfollowed_link(path):
        errors.append('link skipped (not followed)')
        row['status'] = 'error'
        row['error'] = ' | '.join(errors)
        return row, details
    try:
        row['size_bytes'] = path.stat().st_size
    except OSError as exc:
        errors.append(f'stat: {exc}')
    try:
        row['sha256'] = sha256_file(path)
    except OSError as exc:
        errors.append(f'sha256: {exc}')
    try:
        audio = AudioFile(path, easy=False)
        if audio is None:
            errors.append('unsupported or unrecognized audio format')
        else:
            row['audio_type'] = type(audio).__name__
            info = getattr(audio, 'info', None)
            if info:
                for column, attribute in [('duration_seconds', 'length'), ('bitrate_bps', 'bitrate'),
                                          ('sample_rate_hz', 'sample_rate'), ('channels', 'channels')]:
                    value = getattr(info, attribute, None)
                    if value is not None:
                        row[column] = round(value, 3) if attribute == 'length' else value
            tags = extract_tags(audio)
            details = [dict(relative_path=relative, sha256=row['sha256'],
                            tag_key=key, tag_value=value) for key, value in tags]
            for field, aliases in ALIASES.items():
                row[field] = find_alias(tags, aliases)
    except Exception as exc:
        errors.append(f'metadata: {type(exc).__name__}: {exc}')
    row['status'] = 'error' if errors else 'ok'
    row['error'] = ' | '.join(errors)
    return row, details


def iter_audio_files(root):
    def onerror(exc):
        print(f'[warn] skipped directory: {getattr(exc, "filename", None) or exc}', flush=True)

    for dirpath, dirnames, filenames in os.walk(root, followlinks=False, onerror=onerror):
        kept = []
        for name in dirnames:
            child = Path(dirpath) / name
            if is_unfollowed_link(child):
                print(f'[warn] skipped link: {child}', flush=True)
            else:
                kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            path = Path(dirpath) / name
            if path.suffix.lower() in EXTENSIONS:
                yield path


def main():
    parser = argparse.ArgumentParser(description='Export audio file hashes and metadata to CSV (read-only).')
    parser.add_argument('folder', type=Path, help='Folder to scan recursively')
    parser.add_argument('--output', type=Path, default=Path.cwd() / 'audio_metadata_output',
                        help='Output folder (default: ./audio_metadata_output)')
    args = parser.parse_args()
    root = args.folder.expanduser().resolve()
    output = args.output.expanduser().resolve()
    if not root.is_dir():
        parser.error(f'Folder does not exist: {root}')
    output.mkdir(parents=True, exist_ok=True)
    files = sorted(iter_audio_files(root), key=lambda p: str(p).casefold())
    summary_path = output / 'audio_summary.csv'
    detail_path = output / 'audio_metadata_details.csv'
    failures = 0
    with summary_path.open('w', encoding='utf-8-sig', newline='') as sf, \
         detail_path.open('w', encoding='utf-8-sig', newline='') as df:
        sw = csv.DictWriter(sf, fieldnames=SUMMARY_FIELDS)
        dw = csv.DictWriter(df, fieldnames=DETAIL_FIELDS)
        sw.writeheader()
        dw.writeheader()
        for index, path in enumerate(files, 1):
            row, details = inspect_file(path, root)
            sw.writerow({key: csv_cell(row.get(key, '')) for key in SUMMARY_FIELDS})
            dw.writerows({key: csv_cell(item.get(key, '')) for key in DETAIL_FIELDS} for item in details)
            failures += row['status'] != 'ok'
            print(f'[{index}/{len(files)}] {row["status"]}: {row["relative_path"]}', flush=True)
    print(f'Completed: {len(files)} files, {failures} errors')
    print(f'Summary: {summary_path}')
    print(f'Tags:    {detail_path}')
    return 0 if failures == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
