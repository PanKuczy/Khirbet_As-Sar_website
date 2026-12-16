import os
import json
import re
from html.parser import HTMLParser
from bs4 import BeautifulSoup
from bs4 import Comment

# Configuration: IDs or classes to ignore
IGNORED_IDS = ["skip-this-id", "ignore-section"]
IGNORED_CLASSES = ["nav-item", "hidden"]
INDEX_ATTRIBUTE = "flex-search-index"
INDEX_ATTRIBUTE_VALUE = "true"
ID_PATTERN = re.compile(r"^(?:section|paragraph|figcaption|li)-(\d+)$")

# Global counter for unique IDs
unique_id_counter = 0

def add_ids_to_original_source(source, new_ids_by_tag):
    """Add generated IDs without reserializing or reformatting the HTML."""
    line_offsets = []
    offset = 0
    for line in source.splitlines(keepends=True):
        line_offsets.append(offset)
        offset += len(line)

    class SourceUpdater(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=False)
            self.output = []
            self.source_offset = 0

        def source_position(self):
            line, column = self.getpos()
            return line_offsets[line - 1] + column

        def update_start_tag(self, tag, attributes, self_closing=False):
            start_tag = self.get_starttag_text()
            start_position = self.source_position()
            self.output.append(source[self.source_offset:start_position])

            generated_ids = new_ids_by_tag.get(tag, [])
            attribute_names = {name for name, _ in attributes}
            class_names = next(
                (value.split() for name, value in attributes if name == "class" and value),
                [],
            )
            should_ignore = (
                "id" in attribute_names
                or any(name == "id" and value in IGNORED_IDS for name, value in attributes)
                or any(class_name in IGNORED_CLASSES for class_name in class_names)
            )

            if generated_ids and "id" not in attribute_names and not should_ignore:
                generated_id = generated_ids.pop(0)
                if self_closing:
                    start_tag = (
                        f'{start_tag[:-2]} id="{generated_id}"{start_tag[-2:]}'
                    )
                else:
                    start_tag = f'{start_tag[:-1]} id="{generated_id}">'

            self.output.append(start_tag)
            self.source_offset = start_position + len(self.get_starttag_text())

        def handle_starttag(self, tag, attrs):
            self.update_start_tag(tag, attrs)

        def handle_startendtag(self, tag, attrs):
            self.update_start_tag(tag, attrs, self_closing=True)

    parser = SourceUpdater()
    parser.feed(source)
    parser.close()
    parser.output.append(source[parser.source_offset:])
    return "".join(parser.output)

def process_and_update_html(file_path):
    """Process an HTML file, add unique IDs, and extract structured content."""
    global unique_id_counter

    with open(file_path, "r", encoding="utf-8") as file:
        source = file.read()
        soup = BeautifulSoup(source, "html.parser")

    head = soup.find("head")
    if not head or head.get(INDEX_ATTRIBUTE, "").lower() != INDEX_ATTRIBUTE_VALUE:
        return []

#     # Inject the marker only once so repeated runs do not create noisy diffs.
#     if not soup.find(
#         string=lambda text: isinstance(text, Comment)
#         and "FLEXSEARCH ENGINE PROCESSED FILE" in text
#     ):
#         comment = Comment("""  
#   FLEXSEARCH ENGINE PROCESSED FILE
# """)
#         head.insert_before(comment)

    content_list = []
    headings = soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"])
    paragraphs = soup.find_all("p")
    figcaptions = soup.find_all("figcaption")
    list_items = soup.find_all("li")
    new_ids_by_tag = {
        "h1": [],
        "h2": [],
        "h3": [],
        "h4": [],
        "h5": [],
        "h6": [],
        "p": [],
        "figcaption": [],
        "li": [],
    }
    
    # Page title should always be in the "section" property
    page_title = soup.title.string.strip() if soup.title else "Untitled Page"

    # Helper function to check if an element should be ignored
    def should_ignore(element):
        if element.has_attr("id") and element["id"] in IGNORED_IDS:
            return True
        if element.has_attr("class"):
            if any(cls in IGNORED_CLASSES for cls in element["class"]):
                return True
        return False

    # Helper function to assign or retrieve unique IDs
    def get_or_assign_global_id(element, prefix):
        global unique_id_counter
        if not element.has_attr("id"):
            unique_id_counter += 1
            element["id"] = f"{prefix}-{unique_id_counter}"
            new_ids_by_tag[element.name].append(element["id"])
        return element["id"]

    # Process <h> elements: assign title and content to the "title" and "content" properties
    for heading in headings:
        if should_ignore(heading):
            continue
        section_id = get_or_assign_global_id(heading, "section")
        content = heading.text.strip()
        if content:  # Only include if content is not empty
            content_list.append({
                "id": section_id,
                "title": content,  # Title is the heading itself
                "section": page_title,  # Section is always the page title
                "content": content,  # Content is also the heading itself
                "url": f"{os.path.basename(file_path)}#{section_id}"
            })

    # Function to find the most recent heading before the current element
    def find_previous_heading(element):
        # Search for the previous heading by iterating over the elements in reverse
        for sibling in element.find_all_previous(["h1", "h2", "h3", "h4", "h5", "h6"]):
            if not should_ignore(sibling):
                return sibling.text.strip()
        return None

    # Process <p> elements: associate the title from the preceding heading and add the paragraph's content
    for paragraph in paragraphs:
        if should_ignore(paragraph):
            continue
        paragraph_id = get_or_assign_global_id(paragraph, "paragraph")
        content = paragraph.text.strip()
        if content:  # Only include if content is not empty
            # Find the preceding heading and set it as the title
            title = find_previous_heading(paragraph) or "Untitled"
            content_list.append({
                "id": paragraph_id,
                "title": title,  # Title is the last preceding heading
                "section": page_title,  # Section is always the page title
                "content": content,  # Content is the paragraph itself
                "url": f"{os.path.basename(file_path)}#{paragraph_id}"
            })

    # Process <figcaption> elements: assign title and content to the "title" and "content" properties
    for figcaption in figcaptions:
        if should_ignore(figcaption):
            continue
        figcaption_id = get_or_assign_global_id(figcaption, "figcaption")
        content = figcaption.text.strip()
        if content:  # Only include if content is not empty
            content_list.append({
                "id": figcaption_id,
                "title": content,  # Title is the figcaption itself
                "section": page_title,  # Section is always the page title
                "content": content,  # Content is also the figcaption itself
                "url": f"{os.path.basename(file_path)}#{figcaption_id}"
            })

    # Process <li> elements: assign the last preceding heading as the "title" and the list item content as the "content"
    for list_item in list_items:
        if should_ignore(list_item):
            continue
        list_item_id = get_or_assign_global_id(list_item, "li")
        content = list_item.text.strip()
        if content:  # Only include if content is not empty
            # Find the preceding heading and set it as the title
            title = find_previous_heading(list_item) or "Untitled"
            content_list.append({
                "id": list_item_id,
                "title": title,  # Title is the last preceding heading
                "section": page_title,  # Section is always the page title
                "content": content,  # Content is the list item itself
                "url": f"{os.path.basename(file_path)}#{list_item_id}"
            })

    # Save updated HTML back to the file
    with open(file_path, "w", encoding="utf-8") as file:
        file.write(add_ids_to_original_source(source, new_ids_by_tag))

    return content_list

def get_highest_existing_id(directory_path, output_file):
    """Find the highest generated ID in HTML files and the previous index."""
    highest_id = 0

    for filename in os.listdir(directory_path):
        if not filename.endswith(".html"):
            continue

        file_path = os.path.join(directory_path, filename)
        with open(file_path, "r", encoding="utf-8") as file:
            soup = BeautifulSoup(file, "html.parser")

        for element in soup.find_all(id=True):
            match = ID_PATTERN.fullmatch(element["id"])
            if match:
                highest_id = max(highest_id, int(match.group(1)))

    if os.path.exists(output_file):
        with open(output_file, "r", encoding="utf-8") as json_file:
            previous_content = json.load(json_file)

        for item in previous_content:
            match = ID_PATTERN.fullmatch(item.get("id", ""))
            if match:
                highest_id = max(highest_id, int(match.group(1)))

    return highest_id

def process_html_directory(directory_path, output_file):
    """Process all HTML files, update them with IDs, and create a JSON file."""
    global unique_id_counter
    unique_id_counter = get_highest_existing_id(directory_path, output_file)

    all_content = []
    for filename in sorted(os.listdir(directory_path)):
        if filename.endswith(".html"):
            file_path = os.path.join(directory_path, filename)
            print(f"Processing and updating file: {file_path}")
            content = process_and_update_html(file_path)
            all_content.extend(content)

    # Write the combined content to a JSON file
    with open(output_file, "w", encoding="utf-8") as json_file:
        json.dump(all_content, json_file, indent=4, ensure_ascii=False)
    print(f"Content extracted to {output_file}")

# Usage Example
# Replace "html_files_directory" with the path to your directory containing HTML files.
# Replace "output.json" with your desired output file name.
script_directory = os.path.dirname(os.path.abspath(__file__))
html_files_directory = os.path.abspath(os.path.join(script_directory, ".."))
output_json_file = os.path.join(html_files_directory, "pages.json")

if __name__ == "__main__":
    process_html_directory(html_files_directory, output_json_file)
