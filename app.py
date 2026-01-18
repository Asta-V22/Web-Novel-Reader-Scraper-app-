import streamlit as st
import json
import os
from pathlib import Path
from typing import List, Dict, Optional
import re

# Page configuration
st.set_page_config(
    page_title="WN corner",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

class NovelLibrary:
    """Manages the novel library and chapter data."""
    
    def __init__(self, library_path: str = "./data/novels"):
        self.library_path = Path(library_path)
        self.library_path.mkdir(parents=True, exist_ok=True)
        
    def get_novels(self) -> List[Dict]:
        """Get all novels from the library."""
        novels = []
        
        # Look for JSON files
        for json_file in self.library_path.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                    # Extract novel info
                    novel_name = json_file.stem
                    chapters = data.get('chapters', [])
                    
                    # Get title from first successful chapter or use filename
                    title = novel_name.replace('_', ' ').title()
                    author = "Unknown"
                    
                    for chapter in chapters:
                        if chapter.get('success') and chapter.get('metadata'):
                            metadata = chapter['metadata']
                            if 'page_title' in metadata:
                                # Extract novel title from page title
                                page_title = metadata['page_title']
                                title = page_title.split('-')[0].strip() or title
                            if 'author' in metadata:
                                author = metadata['author']
                            break
                    
                    successful_chapters = [c for c in chapters if c.get('success', False)]
                    
                    novels.append({
                        'filename': json_file.name,
                        'title': title,
                        'author': author,
                        'chapter_count': len(successful_chapters),
                        'total_words': sum(c.get('word_count', 0) for c in successful_chapters)
                    })
            except Exception as e:
                st.error(f"Error loading {json_file.name}: {e}")
        
        # Look for text files
        for txt_file in self.library_path.glob("*.txt"):
            try:
                title = txt_file.stem.replace('_', ' ').title()
                with open(txt_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    word_count = len(content.split())
                
                novels.append({
                    'filename': txt_file.name,
                    'title': title,
                    'author': "Unknown",
                    'chapter_count': 1,
                    'total_words': word_count,
                    'is_text_file': True
                })
            except Exception as e:
                st.error(f"Error loading {txt_file.name}: {e}")
        
        return sorted(novels, key=lambda x: x['title'])
    
    def load_chapters(self, filename: str) -> List[Dict]:
        """Load chapters from a specific novel file."""
        file_path = self.library_path / filename
        
        if filename.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                return [{
                    'success': True,
                    'content': content,
                    'metadata': {'chapter_title': 'Full Text'},
                    'word_count': len(content.split())
                }]
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            chapters = data.get('chapters', [])
            return [c for c in chapters if c.get('success', False)]
    
    def search_novels(self, novels: List[Dict], query: str) -> List[Dict]:
        """Search novels by title or author."""
        if not query:
            return novels
        
        query = query.lower()
        return [
            n for n in novels 
            if query in n['title'].lower() or query in n['author'].lower()
        ]


def apply_custom_css(dark_mode: bool, font_size: int):
    """Apply custom CSS based on user preferences."""
    
    if dark_mode:
        bg_color = "#1a1a1a"
        text_color = "#e0e0e0"
        sidebar_bg = "#2d2d2d"
        chapter_bg = "#252525"
        border_color = "#404040"
    else:
        bg_color = "#ffffff"
        text_color = "#1a1a1a"
        sidebar_bg = "#f5f5f5"
        chapter_bg = "#fafafa"
        border_color = "#e0e0e0"
    
    css = f"""
    <style>
        /* Main app background */
        .stApp {{
            background-color: {bg_color};
        }}
        
        /* Sidebar styling */
        [data-testid="stSidebar"] {{
            background-color: {sidebar_bg};
        }}
        
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {{
            color: {text_color};
        }}
        
        /* Chapter content area */
        .chapter-container {{
            background-color: {chapter_bg};
            padding: 2rem;
            border-radius: 10px;
            border: 1px solid {border_color};
            margin: 1rem 0;
            max-width: 800px;
            margin-left: auto;
            margin-right: auto;
        }}
        
        .chapter-content {{
            color: {text_color};
            font-size: {font_size}px;
            line-height: 1.8;
            font-family: 'Georgia', serif;
            text-align: justify;
        }}
        
        .chapter-title {{
            color: {text_color};
            font-size: {font_size + 8}px;
            font-weight: bold;
            margin-bottom: 1.5rem;
            text-align: center;
            border-bottom: 2px solid {border_color};
            padding-bottom: 1rem;
        }}
        
        .chapter-meta {{
            color: {'#888' if dark_mode else '#666'};
            font-size: {font_size - 2}px;
            text-align: center;
            margin-bottom: 2rem;
        }}
        
        /* Novel list item */
        .novel-item {{
            background-color: {chapter_bg};
            padding: 1rem;
            margin: 0.5rem 0;
            border-radius: 5px;
            border: 1px solid {border_color};
            cursor: pointer;
        }}
        
        .novel-item:hover {{
            border-color: {'#4a9eff' if dark_mode else '#2d7dd2'};
        }}
        
        /* Headers and text */
        h1, h2, h3, p, div, span {{
            color: {text_color} !important;
        }}
        
        /* Buttons */
        .stButton > button {{
            background-color: {'#4a9eff' if dark_mode else '#2d7dd2'};
            color: white;
            border: none;
            padding: 0.75rem 2rem;
            font-size: {font_size}px;
            border-radius: 5px;
            cursor: pointer;
            width: 100%;
        }}
        
        .stButton > button:hover {{
            background-color: {'#3a8eef' if dark_mode else '#1d6dc2'};
        }}
        
        /* Input fields */
        .stTextInput > div > div > input {{
            background-color: {chapter_bg};
            color: {text_color};
            border: 1px solid {border_color};
        }}
        
        /* Select boxes */
        .stSelectbox > div > div {{
            background-color: {chapter_bg};
            color: {text_color};
        }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def initialize_session_state():
    """Initialize session state variables."""
    if 'current_novel' not in st.session_state:
        st.session_state.current_novel = None
    if 'current_chapter_index' not in st.session_state:
        st.session_state.current_chapter_index = 0
    if 'dark_mode' not in st.session_state:
        st.session_state.dark_mode = True
    if 'font_size' not in st.session_state:
        st.session_state.font_size = 18
    if 'auto_next' not in st.session_state:
        st.session_state.auto_next = False


def render_sidebar(library: NovelLibrary):
    """Render the sidebar with novel selection and settings."""
    with st.sidebar:
        st.title("📚 Novel Reader")
        
        # Search bar
        st.subheader("🔍 Search")
        search_query = st.text_input("Search novels...", key="search", label_visibility="collapsed")
        
        # Get and filter novels
        all_novels = library.get_novels()
        novels = library.search_novels(all_novels, search_query)
        
        if not novels:
            st.warning("No novels found. Place JSON or TXT files in the './data/novels' folder.")
            return None, None
        
        st.subheader(f"📖 Library ({len(novels)} novels)")
        
        # Display novels
        selected_novel = None
        for novel in novels:
            with st.container():
                if st.button(
                    f"**{novel['title']}**\n"
                    f"by {novel['author']}\n"
                    f"📄 {novel['chapter_count']} chapters | "
                    f"📝 {novel['total_words']:,} words",
                    key=f"novel_{novel['filename']}",
                    use_container_width=True
                ):
                    st.session_state.current_novel = novel['filename']
                    st.session_state.current_chapter_index = 0
                    selected_novel = novel['filename']
        
        st.divider()
        
        # Settings
        st.subheader("⚙️ Settings")
        
        # Dark mode toggle
        st.session_state.dark_mode = st.toggle(
            "🌙 Dark Mode",
            value=st.session_state.dark_mode
        )
        
        # Font size slider
        st.session_state.font_size = st.slider(
            "Font Size",
            min_value=12,
            max_value=28,
            value=st.session_state.font_size,
            step=1
        )
        
        # Auto-next toggle
        st.session_state.auto_next = st.toggle(
            "⏭️ Auto-next Chapter",
            value=st.session_state.auto_next
        )
        
        return selected_novel or st.session_state.current_novel, novels


def render_chapter(chapter: Dict, chapter_num: int, total_chapters: int, font_size: int):
    """Render a single chapter."""
    
    # Chapter title
    title = chapter.get('metadata', {}).get('chapter_title', f'Chapter {chapter_num}')
    
    st.markdown(f'<div class="chapter-container">', unsafe_allow_html=True)
    st.markdown(f'<div class="chapter-title">{title}</div>', unsafe_allow_html=True)
    
    # Chapter metadata
    word_count = chapter.get('word_count', 0)
    read_time = max(1, word_count // 200)  # Assume 200 words per minute
    
    st.markdown(
        f'<div class="chapter-meta">'
        f'Chapter {chapter_num} of {total_chapters} | '
        f'{word_count:,} words | '
        f'~{read_time} min read'
        f'</div>',
        unsafe_allow_html=True
    )
    
    # Chapter content
    content = chapter.get('content', '')
    paragraphs = content.split('\n\n')
    
    formatted_content = '<div class="chapter-content">'
    for para in paragraphs:
        if para.strip():
            formatted_content += f'<p>{para.strip()}</p>'
    formatted_content += '</div>'
    
    st.markdown(formatted_content, unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)


def main():
    """Main application function."""
    
    initialize_session_state()
    library = NovelLibrary()
    
    # Apply custom CSS
    apply_custom_css(st.session_state.dark_mode, st.session_state.font_size)
    
    # Render sidebar and get selected novel
    selected_novel, novels = render_sidebar(library)
    
    # Main content area
    if not selected_novel:
        st.title("Welcome to Novel Reader! 📚")
        st.markdown("""
        ### Getting Started
        
        1. Place your novel JSON or TXT files in `./data/novels/` folder
        2. Select a novel from the sidebar
        3. Adjust your reading preferences in the settings
        4. Enjoy reading!
        
        **Supported formats:**
        - JSON files from the novel scraper
        - Plain text (.txt) files
        
        Use the search bar to quickly find novels in your library.
        """)
        return
    
    # Load chapters
    try:
        chapters = library.load_chapters(selected_novel)
        
        if not chapters:
            st.error("No chapters found in this novel.")
            return
        
        # Chapter navigation
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col1:
            if st.button("⬅️ Previous", use_container_width=True):
                if st.session_state.current_chapter_index > 0:
                    st.session_state.current_chapter_index -= 1
                    st.rerun()
        
        with col2:
            st.session_state.current_chapter_index = st.selectbox(
                "Chapter",
                range(len(chapters)),
                index=st.session_state.current_chapter_index,
                format_func=lambda x: f"Chapter {x + 1} of {len(chapters)}",
                label_visibility="collapsed"
            )
        
        with col3:
            if st.button("Next ➡️", use_container_width=True):
                if st.session_state.current_chapter_index < len(chapters) - 1:
                    st.session_state.current_chapter_index += 1
                    st.rerun()
        
        # Display current chapter
        current_chapter = chapters[st.session_state.current_chapter_index]
        render_chapter(
            current_chapter,
            st.session_state.current_chapter_index + 1,
            len(chapters),
            st.session_state.font_size
        )
        
        # Auto-next button at the bottom
        st.divider()
        
        col_left, col_center, col_right = st.columns([1, 2, 1])
        
        with col_center:
            if st.session_state.current_chapter_index < len(chapters) - 1:
                if st.button("📖 Continue to Next Chapter", use_container_width=True, type="primary"):
                    st.session_state.current_chapter_index += 1
                    st.rerun()
            else:
                st.success("✨ You've reached the end of this novel!")
                if st.button("🔄 Start Over", use_container_width=True):
                    st.session_state.current_chapter_index = 0
                    st.rerun()
        
    except Exception as e:
        st.error(f"Error loading novel: {e}")


if __name__ == "__main__":
    main()