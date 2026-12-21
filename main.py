import argparse
import re
import sys
from pathlib import Path


TIMING = re.compile(
    r'(?P<leading>[ \t]*)(?P<start>\d{2,}:\d{2}:\d{2},\d{3})'
    r'(?P<arrow>[ \t]+-->[ \t]+)(?P<end>\d{2,}:\d{2}:\d{2},\d{3})'
    r'(?P<trailing>[ \t]*)'
)


def parse_timestamp(value):
    hours, minutes, rest = value.split(':')
    seconds, milliseconds = rest.split(',')
    if int(minutes) >= 60 or int(seconds) >= 60:
        raise ValueError(f'Invalid timestamp: {value}')
    return (((int(hours) * 60 + int(minutes)) * 60 + int(seconds)) * 1000
            + int(milliseconds))


def format_timestamp(value, hour_width):
    hours, remainder = divmod(value, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, milliseconds = divmod(remainder, 1000)
    return f'{hours:0{hour_width}d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}'


def shift_srt(content, offset):
    lines = content.splitlines(keepends=True)
    cue = []
    cue_count = 0

    def shift_cue(indices):
        nonlocal cue_count
        if not indices:
            return
        cue_count += 1
        if len(indices) < 3:
            raise ValueError(f'Cue {cue_count} must have a number, timing line, and text')
        number = lines[indices[0]].rstrip('\r\n')
        if cue_count == 1:
            number = number.removeprefix('\ufeff')
        if not re.fullmatch(r'[0-9]+', number):
            raise ValueError(f'Invalid number in cue {cue_count}')
        timing_index = indices[1]
        original = lines[timing_index]
        body = original.rstrip('\r\n')
        ending = original[len(body):]
        match = TIMING.fullmatch(body)
        if not match:
            raise ValueError(f'Invalid timing line in cue {cue_count}')
        start = parse_timestamp(match['start'])
        end = parse_timestamp(match['end'])
        if end < start:
            raise ValueError(f'End precedes start in cue {cue_count}')
        if start + offset < 0 or end + offset < 0:
            raise ValueError(f'Timestamp in cue {cue_count} would be before zero')
        shifted_start = format_timestamp(start + offset, len(match['start'].split(':')[0]))
        shifted_end = format_timestamp(end + offset, len(match['end'].split(':')[0]))
        lines[timing_index] = (match['leading'] + shifted_start + match['arrow']
                               + shifted_end + match['trailing'] + ending)

    for index, line in enumerate(lines):
        if line.strip() == '':
            shift_cue(cue)
            cue = []
        else:
            cue.append(index)
    shift_cue(cue)
    if not cue_count:
        raise ValueError('Input contains no cues')
    return ''.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Shift SRT timestamps by a signed number of milliseconds.')
    parser.add_argument('input', type=Path, help='input SRT file')
    parser.add_argument('offset', type=int, help='signed offset in milliseconds, such as +500 or -1000')
    parser.add_argument('output', type=Path, help='output SRT file')
    parser.add_argument('--force', action='store_true', help='replace an existing output file (never the input)')
    args = parser.parse_args(argv)

    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError('Output must not be the input file')
        if args.output.exists() and args.input.samefile(args.output):
            raise ValueError('Output must not be the input file')
        with args.input.open('r', encoding='utf-8', newline='') as source:
            result = shift_srt(source.read(), args.offset)
        with args.output.open('w' if args.force else 'x', encoding='utf-8', newline='') as destination:
            destination.write(result)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
