# FamilyDocs Android Application (Python + KivyMD)
# Designed for offline-first, private family document storage with latest Material Design 3 guidelines.
# No cloud sync. All family member folders and documents are stored securely in the local app directory sandbox.

import os
import shutil
import json
from datetime import datetime

# Import Kivy and KivyMD components
from kivy.lang import Builder
from kivy.utils import platform
from kivy.core.window import Window
from kivymd.app import MDApp
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDFillRoundFlatButton, MDFlatButton, MDIconButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.filemanager import MDFileManager
from kivymd.uix.list import ThreeLineAvatarIconListItem, IconLeftWidget, IconRightWidget
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.textfield import MDTextField
from kivy.properties import StringProperty, NumericProperty

# Material Design 3 UI layout definition using Kivy Language (KV)
KV = '''
MDBoxLayout:
    orientation: 'vertical'
    md_bg_color: app.theme_cls.bg_normal

    # Elegant Top App Bar (Material Design 3 style)
    MDTopAppBar:
        id: top_app_bar
        title: "FamilyDocs"
        anchor_title: "left"
        elevation: 2
        md_bg_color: app.theme_cls.primary_color
        specific_text_color: 1, 1, 1, 1
        left_action_items: [["arrow-left", lambda x: app.go_back()]] if app.active_member_id else [["folder-heart", lambda x: None]]
        right_action_items: [["theme-light-dark", lambda x: app.toggle_theme()]]

    # Main Scrollable Documents Container
    MDBoxLayout:
        orientation: 'vertical'
        padding: "16dp"
        spacing: "12dp"

        # Search Bar Row (searches current view context)
        MDCard:
            size_hint_y: None
            height: "48dp"
            padding: "8dp"
            radius: [12, ]
            elevation: 1
            md_bg_color: app.theme_cls.bg_light
            
            MDBoxLayout:
                spacing: "8dp"
                MDIconButton:
                    icon: "magnify"
                    pos_hint: {"center_y": .5}
                TextInput:
                    id: search_input
                    hint_text: "Search folder or documents..."
                    background_color: 0, 0, 0, 0
                    cursor_color: app.theme_cls.primary_color
                    multiline: False
                    pos_hint: {"center_y": .5}
                    on_text: app.filter_items(self.text)

        # Context Heading Banner
        MDBoxLayout:
            size_hint_y: None
            height: "40dp"
            spacing: "10dp"
            
            MDIcon:
                icon: "folder" if not app.active_member_id else "folder-open"
                theme_text_color: "Custom"
                text_color: app.theme_cls.primary_color
                pos_hint: {"center_y": .5}
                size_hint_x: None
                width: "24dp"
            MDLabel:
                id: context_title
                text: "Family Folders" if not app.active_member_id else "Active Folder Docs"
                font_style: "Subtitle1"
                bold: True
                theme_text_color: "Primary"
                pos_hint: {"center_y": .5}

        # Scrollable container for Folders or Files list
        ScrollView:
            MDList:
                id: list_container
                spacing: "8dp"

    # Floating Action button triggers action based on current state
    MDFloatingActionButton:
        id: fab_button
        icon: "plus"
        md_bg_color: app.theme_cls.primary_color
        text_color: 1, 1, 1, 1
        pos_hint: {"right": 0.95, "bottom": 0.05}
        on_release: app.on_fab_click()
'''

class FolderItem(ThreeLineAvatarIconListItem):
    member_id = StringProperty()
    member_name = StringProperty()

class DocumentItem(ThreeLineAvatarIconListItem):
    doc_id = StringProperty()
    file_path = StringProperty()

class FamilyDocsApp(MDApp):
    # Reactive state variables
    active_member_id = StringProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.manager_open = False
        self.file_manager = None
        self.dialog = None
        self.members = []
        self.documents = []
        
        # Local sandboxed directory for storage
        self.storage_dir = os.path.join(os.path.expanduser("~"), "FamilyDocs_Vault")
        if not os.path.exists(self.storage_dir):
            os.makedirs(self.storage_dir)
            
        self.db_file_members = os.path.join(self.storage_dir, "members_metadata.json")
        self.db_file_docs = os.path.join(self.storage_dir, "docs_metadata.json")
        self.load_metadata()

    def build(self):
        # Configure Material Theme colors
        self.theme_cls.primary_palette = "DeepPurple"
        self.theme_cls.accent_palette = "Amber"
        self.theme_cls.theme_style = "Light"  # Default light mode
        
        # Adjust screen size if on desktop for mobile preview format
        if platform not in ["android", "ios"]:
            Window.size = (360, 640)
            
        self.root_widget = Builder.load_string(KV)
        return self.root_widget

    def on_start(self):
        self.refresh_ui()

    def toggle_theme(self):
        """Toggle between Light and Dark themes instantly."""
        if self.theme_cls.theme_style == "Light":
            self.theme_cls.theme_style = "Dark"
        else:
            self.theme_cls.theme_style = "Light"

    def load_metadata(self):
        """Loads locally stored metadata catalog for both family folders and documents."""
        # Load Members
        if os.path.exists(self.db_file_members):
            try:
                with open(self.db_file_members, 'r') as f:
                    self.members = json.load(f)
            except Exception:
                self.members = []
        else:
            self.members = []

        # If completely empty, seed a default folder
        if not self.members:
            self.members = [{
                "id": "member_myself",
                "name": "My Personal Vault",
                "relationship": "Myself",
                "createdAt": datetime.now().strftime("%Y-%m-%d")
            }]
            self.save_metadata()

        # Load Documents
        if os.path.exists(self.db_file_docs):
            try:
                with open(self.db_file_docs, 'r') as f:
                    self.documents = json.load(f)
            except Exception:
                self.documents = []
        else:
            self.documents = []

    def save_metadata(self):
        """Saves offline database catalog state."""
        try:
            with open(self.db_file_members, 'w') as f:
                json.dump(self.members, f, indent=4)
            with open(self.db_file_docs, 'w') as f:
                json.dump(self.documents, f, indent=4)
        except Exception as e:
            print(f"Error saving metadata: {e}")

    def on_fab_click(self):
        """FAB behavior changes depending on context: Add Folder or Add Document."""
        if not self.active_member_id:
            # Main screen: Add family member folder
            self.open_add_member_dialog()
        else:
            # Active folder screen: Add document specific to active member
            self.open_file_manager()

    def go_back(self):
        """Returns to main screen cabinet folder layout."""
        self.active_member_id = None
        self.refresh_ui()

    def open_add_member_dialog(self):
        """Displays material dialog to quickly input new family member and relationship."""
        # Use custom text inputs
        layout = MDBoxLayout(orientation='vertical', spacing="12dp", size_hint_y=None, height="140dp")
        self.name_input = MDTextField(hint_text="Full Name", required=True)
        self.relation_input = MDTextField(hint_text="Relationship (Spouse, Son, Mother etc.)", required=True)
        
        layout.add_widget(self.name_input)
        layout.add_widget(self.relation_input)

        self.dialog = MDDialog(
            title="Create Family Folder",
            type="custom",
            content_cls=layout,
            buttons=[
                MDFlatButton(
                    text="Cancel",
                    on_release=lambda x: self.dialog.dismiss()
                ),
                MDFillRoundFlatButton(
                    text="Create",
                    on_release=lambda x: self.save_new_member()
                ),
            ],
        )
        self.dialog.open()

    def save_new_member(self):
        name = self.name_input.text.strip()
        relation = self.relation_input.text.strip()
        
        if not name or not relation:
            return
            
        new_id = f"member_{int(datetime.now().timestamp())}"
        new_member = {
            "id": new_id,
            "name": name,
            "relationship": relation,
            "createdAt": datetime.now().strftime("%Y-%m-%d")
        }
        
        self.members.append(new_member)
        self.save_metadata()
        self.dialog.dismiss()
        self.refresh_ui()

    def open_folder(self, member_id):
        """Sets active member folder and updates list."""
        self.active_member_id = member_id
        self.refresh_ui()

    def open_file_manager(self):
        """Launches Material file explorer to select PDF, JPEG, PNG formats."""
        if not self.file_manager:
            self.file_manager = MDFileManager(
                exit_manager=self.exit_file_manager,
                select_path=self.select_document_path,
                preview=True
            )
        path = "/storage/emulated/0/Download" if platform == "android" else os.path.expanduser("~")
        if not os.path.exists(path):
            path = os.path.expanduser("~")
        self.file_manager.show(path)
        self.manager_open = True

    def select_document_path(self, path):
        """Handles document selection and secure transfer to app sandbox for specific folder."""
        self.exit_file_manager()
        
        ext = os.path.splitext(path)[1].lower()
        if ext not in ['.pdf', '.jpg', '.jpeg', '.png', '.txt']:
            self.show_toast_dialog("Error", "Unsupported format. Please select a PDF, JPEG, PNG, or Text file.")
            return
            
        file_name = os.path.basename(path)
        dest_path = os.path.join(self.storage_dir, f"{int(datetime.now().timestamp())}_{file_name}")
        
        try:
            shutil.copy(path, dest_path)
            
            doc_id = f"doc_{int(datetime.now().timestamp())}"
            new_doc = {
                "id": doc_id,
                "memberId": self.active_member_id, # Link document directly to folder
                "title": os.path.splitext(file_name)[0],
                "fileName": file_name,
                "fileSize": os.path.getsize(dest_path),
                "filePath": dest_path,
                "uploadedAt": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            
            self.documents.insert(0, new_doc)
            self.save_metadata()
            self.refresh_ui()
            self.show_toast_dialog("Success", f"Document saved directly inside this folder as '{new_doc['title']}'")
        except Exception as e:
            self.show_toast_dialog("Error", f"Failed to import file safely: {str(e)}")

    def exit_file_manager(self, *args):
        if self.file_manager:
            self.file_manager.close()
        self.manager_open = False

    def refresh_ui(self, filtered_items=None):
        """Re-renders the dynamic List element. Shows Folders or Documents depending on navigation path."""
        list_widget = self.root_widget.ids.list_container
        list_widget.clear_widgets()
        
        # Update App Bar & Title based on state
        if not self.active_member_id:
            # MAIN VIEW: Display all family folders
            self.root_widget.ids.top_app_bar.title = "FamilyDocs Cabinet"
            self.root_widget.ids.context_title.text = "Family Folders"
            self.root_widget.ids.fab_button.icon = "folder-plus"
            
            items = filtered_items if filtered_items is not None else self.members
            for member in items:
                # Count files inside
                files_count = len([d for d in self.documents if d.get("memberId") == member["id"]])
                
                item = FolderItem(
                    text=member["name"],
                    secondary_text=f"Relationship: {member['relationship']}",
                    tertiary_text=f"Stored Local Files: {files_count} documents",
                    member_id=member["id"],
                    member_name=member["name"],
                    on_release=lambda x, m_id=member["id"]: self.open_folder(m_id)
                )
                
                left_widget = IconLeftWidget(icon="folder-heart")
                item.add_widget(left_widget)
                
                # Right action: Delete folder safely
                right_widget = IconRightWidget(
                    icon="trash-can-outline",
                    theme_text_color="Custom",
                    text_color=[0.9, 0.1, 0.1, 1],
                    on_release=lambda x, m_id=member["id"]: self.confirm_delete_member(m_id)
                )
                item.add_widget(right_widget)
                list_widget.add_widget(item)
        else:
            # FOLDER VIEW: Display only files matching the active member's folder
            member = next((m for m in self.members if m["id"] == self.active_member_id), None)
            folder_name = member["name"] if member else "Folder Documents"
            
            self.root_widget.ids.top_app_bar.title = f"📁 {folder_name}"
            self.root_widget.ids.context_title.text = "Option: Tap + to Add Document here"
            self.root_widget.ids.fab_button.icon = "file-plus"
            
            all_folder_docs = [d for d in self.documents if d.get("memberId") == self.active_member_id]
            items = filtered_items if filtered_items is not None else all_folder_docs
            
            for doc in items:
                size_kb = doc["fileSize"] / 1024
                ext = os.path.splitext(doc["fileName"])[1].upper().replace('.', '')
                
                icon_name = "file-pdf-box" if "PDF" in ext else "image" if ext in ["JPG", "JPEG", "PNG"] else "file-document"
                
                item = DocumentItem(
                    text=doc["title"],
                    secondary_text=f"{doc['fileName']} • {size_kb:.1f} KB",
                    tertiary_text=f"Stored: {doc['uploadedAt']} • {ext}",
                    doc_id=doc["id"],
                    file_path=doc["filePath"]
                )
                
                left_widget = IconLeftWidget(icon=icon_name)
                item.add_widget(left_widget)
                
                right_widget = IconRightWidget(
                    icon="trash-can-outline",
                    theme_text_color="Custom",
                    text_color=[0.9, 0.1, 0.1, 1],
                    on_release=lambda x, d_id=doc["id"]: self.confirm_delete_document(d_id)
                )
                item.add_widget(right_widget)
                list_widget.add_widget(item)

    def filter_items(self, query):
        """Instant filter query logic across active view components."""
        if not query.strip():
            self.refresh_ui()
            return
            
        if not self.active_member_id:
            # Filter folders
            filtered = [m for m in self.members if query.lower() in m["name"].lower() or query.lower() in m["relationship"].lower()]
            self.refresh_ui(filtered)
        else:
            # Filter files in active folder
            all_folder_docs = [d for d in self.documents if d.get("memberId") == self.active_member_id]
            filtered = [d for d in all_folder_docs if query.lower() in d["title"].lower() or query.lower() in d["fileName"].lower()]
            self.refresh_ui(filtered)

    def confirm_delete_member(self, member_id):
        """Dialog caution check before dropping family member folder and documents."""
        self.dialog = MDDialog(
            title="Delete Folder?",
            text="This will delete the family folder and ALL local files stored inside. This is irreversible.",
            buttons=[
                MDFlatButton(
                    text="Cancel",
                    on_release=lambda x: self.dialog.dismiss()
                ),
                MDFillRoundFlatButton(
                    text="Delete All",
                    md_bg_color=[0.9, 0.1, 0.1, 1],
                    on_release=lambda x: self.delete_member(member_id)
                ),
            ],
        )
        self.dialog.open()

    def delete_member(self, member_id):
        self.dialog.dismiss()
        
        # 1. Clean up associated file binaries
        member_docs = [d for d in self.documents if d.get("memberId") == member_id]
        for doc in member_docs:
            try:
                if os.path.exists(doc["filePath"]):
                    os.remove(doc["filePath"])
            except Exception:
                pass
                
        # 2. Update memory records
        self.documents = [d for d in self.documents if d.get("memberId") != member_id]
        self.members = [m for m in self.members if m["id"] != member_id]
        
        self.save_metadata()
        self.refresh_ui()

    def confirm_delete_document(self, doc_id):
        self.dialog = MDDialog(
            title="Delete Document?",
            text="Permanently delete this file from your cabinet folder? This cannot be undone.",
            buttons=[
                MDFlatButton(
                    text="Cancel",
                    on_release=lambda x: self.dialog.dismiss()
                ),
                MDFillRoundFlatButton(
                    text="Delete",
                    md_bg_color=[0.9, 0.1, 0.1, 1],
                    on_release=lambda x: self.delete_document(doc_id)
                ),
            ],
        )
        self.dialog.open()

    def delete_document(self, doc_id):
        self.dialog.dismiss()
        doc = next((d for d in self.documents if d["id"] == doc_id), None)
        if doc:
            try:
                if os.path.exists(doc["filePath"]):
                    os.remove(doc["filePath"])
                self.documents.remove(doc)
                self.save_metadata()
                self.refresh_ui()
            except Exception as e:
                self.show_toast_dialog("Error", f"Could not clear local file: {str(e)}")

    def show_toast_dialog(self, title, text):
        self.dialog = MDDialog(
            title=title,
            text=text,
            buttons=[
                MDFlatButton(
                    text="OK",
                    on_release=lambda x: self.dialog.dismiss()
                )
            ]
        )
        self.dialog.open()

if __name__ == '__main__':
    FamilyDocsApp().run()
