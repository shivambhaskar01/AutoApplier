
# import re

# def extract_form_key2(js_text: str) -> str | None:
#     match = re.search(r'key:"initUploader".*?d\s*=\s*"([A-Za-z0-9]+)"', js_text, re.DOTALL)
#     if match:
#         return match.group(1)
#     match = re.search(r'd\s*=\s*"([A-Za-z0-9]{10,})"', js_text)
#     return match.group(1) if match else None



import re


def extract_form_key2(js_text: str) -> str | None:
    # Primary/expected Naukri uploader pattern.
    match = re.search(
        r'key:"initUploader".{0,5000}?d\s*=\s*"([A-Za-z0-9]+)"',
        js_text,
        re.DOTALL,
    )

    if match:
        return match.group(1)

    # Some bundles may expose the value as formKey directly.
    patterns = [
        # New Next.js profile page: e.append("formKey","F51f...") in the
        # lazily loaded ResumePreview chunk.
        r'append\(\s*["\']formKey["\']\s*,\s*["\']([A-Za-z0-9]{8,})["\']\s*\)',
        r'["\']formKey["\']\s*:\s*["\']([A-Za-z0-9]{10,})["\']',
        r'\bformKey\s*:\s*["\']([A-Za-z0-9]{10,})["\']',
    ]

    for pattern in patterns:
        match = re.search(pattern, js_text)
        if match:
            return match.group(1)

    return None

def extract_all_js_urls(html: str):
    return re.findall(r'<script[^>]+src="([^"]*\.js[^"]*)"', html)

def extract_module_version(js_text: str, module: str) -> str | None:
    match = re.search(r'\b' + re.escape(module) + r'\s*:\s*"(_v\d+)"', js_text)
    return match.group(1) if match else None


def lazy_chunk_url(runtime_js: str, runtime_url: str, name: str) -> str | None:
    """
    Build the URL of a lazily loaded Next.js chunk from the webpack runtime.

    The runtime holds two maps: {id: "Name"} and {id: "hash"}.
    Result: <base>/static/chunks/<name>.<hash>.js
    """
    id_match = re.search(r'\b(\d+):"' + re.escape(name) + r'"', runtime_js)
    if not id_match or "/static/chunks/" not in runtime_url:
        return None
    hash_match = re.search(
        r'\b' + id_match.group(1) + r':"([0-9a-f]{8,})"', runtime_js
    )
    if not hash_match:
        return None
    base = runtime_url.split("/static/chunks/")[0]
    return f"{base}/static/chunks/{name}.{hash_match.group(1)}.js"
