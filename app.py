from flask import Flask, render_template_string
from bs4 import BeautifulSoup

app = Flask(__name__)

# Sample card HTML (this would be the parsed card object in your case)
first_card_html = """<div class="cardbox">...</div>"""  # Replace this with str(first_card_soup)

@app.route('/')
def index():
    # Use render_template_string to render HTML directly
    return render_template_string(first_card_html)

if __name__ == '__main__':
    app.run(debug=True)