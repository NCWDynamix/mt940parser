from flask import Flask, request, jsonify
import tempfile
import os
import re

app = Flask(__name__)

@app.route('/parse', methods=['POST'])
def parse_mt940():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['file']
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        file.save(tmp.name)
        try:
            with open(tmp.name, 'rb') as f:
                raw = f.read()
                text = raw.decode('windows-1250', errors='ignore')

            lines = text.splitlines()

            entries = []
            buffer = []

            for line in lines:
                if line.startswith(":61:"):
                    if buffer:
                        entries.append(buffer)
                        buffer = []
                    buffer = [line]
                elif line.startswith(":86:") or line.startswith("~"):
                    buffer.append(line)
            if buffer:
                entries.append(buffer)

            results = []

            for chunk in entries:
                amount_match = re.search(r'D(\d{1,},\d{2})', chunk[0])
                date_match = re.search(r':61:(\d{6})', chunk[0])
                amount = -float(amount_match.group(1).replace(',', '.')) if amount_match else 0.0
                date = f"20{date_match.group(1)[0:2]}-{date_match.group(1)[2:4]}-{date_match.group(1)[4:6]}" if date_match else ''

                raw_desc = ' '.join(chunk[2:]) if len(chunk) > 2 else ''
                desc_clean = (
                    raw_desc
                    .replace('~', ' ')
                    .replace('\n', ' ')
                    .replace('¤', 'Ą')
                    .replace('©', 'Ę')
                    .replace('ť', 'Ł')
                    .replace('˘', 'Ó')
                    .replace('ŕ', 'Ż')
                    .replace('Đ', 'Ź')
                    .replace('—', 'Ś')
                    .replace('«', 'Ć')
                    .replace('¶', 'Ń')
                )
                desc_clean = re.sub(r'\s+', ' ', desc_clean).strip()

                results.append({
                    'date': date,
                    'amount': amount,
                    'currency': 'PLN',
                    'description': desc_clean
                })

        except Exception as e:
            return jsonify({'error': 'Parsing failed', 'details': str(e)}), 500
        finally:
            os.unlink(tmp.name)

    return jsonify(results)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
