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


VTT_TIME = r'(?:[0-9]{2,}:)?[0-5][0-9]:[0-5][0-9]\.[0-9]{3}'
VTT_CUE = re.compile(rf'({VTT_TIME})([ \t]+-->[ \t]+)({VTT_TIME})([ \t].*)?')


def shift_vtt(content, offset):
    lines = content.splitlines(keepends=True)
    header = lines[0].lstrip('\ufeff').rstrip('\r\n') if lines else ''
    if not re.fullmatch(r'WEBVTT(?:[ \t].*)?', header) or '-->' in header:
        raise ValueError('Invalid WebVTT header')
    index = 1
    while index < len(lines) and lines[index].strip():
        if '-->' in lines[index]:
            raise ValueError('Expected blank line after header')
        index += 1
    previous = -1
    while index < len(lines):
        if not lines[index].strip():
            index += 1
            continue
        first = index
        while index < len(lines) and lines[index].strip():
            index += 1
        label = lines[first].strip()
        if re.match(r'^NOTE(?:[ \t]|$)', label) or label in {'STYLE', 'REGION'}:
            continue
        row = first if '-->' in label else first + 1
        if row + 1 >= index:
            raise ValueError('Expected cue timing and text')
        body = lines[row].rstrip('\r\n')
        match = VTT_CUE.fullmatch(body)
        if not match or body.count('-->') != 1 or any('-->' in s for s in lines[row+1:index]):
            raise ValueError(f'Invalid WebVTT cue at line {row+1}')

        def shifted(value):
            short = value.count(':') == 1
            full = '00:' + value if short else value
            ms = parse_timestamp(full.replace('.', ',')) + offset
            if ms < 0:
                raise ValueError('Timestamp before zero')
            text = format_timestamp(ms, len(full.split(':')[0])).replace(',', '.')
            return ms, text[3:] if short and ms < 3600000 else text

        start, left = shifted(match[1])
        end, right = shifted(match[3])
        if start < previous or end <= start:
            raise ValueError('Invalid WebVTT cue order or duration')
        previous = start
        lines[row] = left + match[2] + right + (match[4] or '') + lines[row][len(body):]
    if previous < 0:
        raise ValueError('No WebVTT cues')
    return ''.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Shift SRT or WebVTT timestamps by a signed number of milliseconds.')
    parser.add_argument('input', type=Path, help='input SRT or WebVTT file')
    parser.add_argument('offset', type=int, help='signed offset in milliseconds, such as +500 or -1000')
    parser.add_argument('output', type=Path, help='output file in the same format')
    parser.add_argument('--force', action='store_true', help='replace an existing output file (never the input)')
    args = parser.parse_args(argv)

    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError('Output must not be the input file')
        if args.output.exists() and args.input.samefile(args.output):
            raise ValueError('Output must not be the input file')
        with args.input.open('r', encoding='utf-8', newline='') as source:
            content = source.read()
            shift = shift_vtt if content.lstrip('\ufeff').startswith('WEBVTT') else shift_srt
            result = shift(content, args.offset)
        with args.output.open('w' if args.force else 'x', encoding='utf-8', newline='') as destination:
            destination.write(result)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
