from aqt import mw
from aqt.qt import *
from aqt.utils import showInfo
from anki.collection import Collection
from anki.decks import DeckId
import sys

class ClozeCreatorDialog(QDialog):
    def __init__(self, parent, note_ids, browser=None):
        super().__init__(parent)
        self.note_ids = note_ids
        self.browser = browser
        self.settings = {}
        self.target_model_fields = []  # Lưu các field của model đích
        self.setup_ui()
        self.load_data()
        
        # Kết nối signal khi model thay đổi
        self.model_combo.currentIndexChanged.connect(self.on_model_changed)
    
    def setup_ui(self):
        """Thiết lập giao diện dialog"""
        self.setWindowTitle("Cloze Creator")
        self.setMinimumWidth(600)
        
        # Lấy kích thước màn hình
        screen = QApplication.primaryScreen().availableGeometry()
        max_height = int(screen.height() * 0.8)  # 80% chiều cao màn hình
        
        # Tạo main layout với scroll area
        main_layout = QVBoxLayout(self)
        
        # Tạo scroll area
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Tạo widget nội dung
        content_widget = QWidget()
        self.content_layout = QVBoxLayout(content_widget)
        
        # Thông tin
        info_label = QLabel(f"Creating cloze from {len(self.note_ids)} selected note(s)")
        info_label.setStyleSheet("font-weight: bold; padding: 5px;")
        self.content_layout.addWidget(info_label)
        
        # Tạo tab widget
        tab_widget = QTabWidget()
        
        # Tab 1: Basic Settings
        basic_tab = QWidget()
        basic_layout = QVBoxLayout(basic_tab)
        
        # Model selection
        model_group = QGroupBox("Note Type Settings")
        model_layout = QVBoxLayout()
        
        self.model_combo = QComboBox()
        self.load_models()
        model_layout.addWidget(QLabel("Target Cloze Model:"))
        model_layout.addWidget(self.model_combo)
        
        self.create_model_cb = QCheckBox("Create model if not exists (with cloze_sentence field)")
        self.create_model_cb.setChecked(True)
        model_layout.addWidget(self.create_model_cb)
        
        model_group.setLayout(model_layout)
        basic_layout.addWidget(model_group)
        
        # Field selection for cloze creation
        cloze_fields_group = QGroupBox("Cloze Field Selection")
        cloze_fields_layout = QFormLayout()
        
        self.word_field_combo = QComboBox()
        cloze_fields_layout.addRow("Word field (word to hide):", self.word_field_combo)
        
        self.sentence_field_combo = QComboBox()
        cloze_fields_layout.addRow("Sentence field (contains the word):", self.sentence_field_combo)
        
        # Cloze type selection
        self.cloze_type_combo = QComboBox()
        self.cloze_type_combo.addItems([
            "Hide only word in sentence",
            "Hide full sentence with word hint",
            "Hide full sentence"
        ])
        cloze_fields_layout.addRow("Cloze type:", self.cloze_type_combo)
        
        # Options for word replacement
        options_group = QGroupBox("Word Replacement Options")
        options_layout = QVBoxLayout()
        
        self.replace_all_cb = QCheckBox("Replace all occurrences of the word")
        self.replace_all_cb.setChecked(True)
        options_layout.addWidget(self.replace_all_cb)
        
        self.case_sensitive_cb = QCheckBox("Case sensitive replacement")
        self.case_sensitive_cb.setChecked(False)
        options_layout.addWidget(self.case_sensitive_cb)
        
        self.preserve_formatting_cb = QCheckBox("Preserve original formatting")
        self.preserve_formatting_cb.setChecked(True)
        options_layout.addWidget(self.preserve_formatting_cb)
        
        options_group.setLayout(options_layout)
        cloze_fields_layout.addRow(options_group)
        
        cloze_fields_group.setLayout(cloze_fields_layout)
        basic_layout.addWidget(cloze_fields_group)
        
        # Deck selection
        deck_group = QGroupBox("Deck Settings")
        deck_layout = QVBoxLayout()
        
        self.deck_combo = QComboBox()
        self.load_decks()
        deck_layout.addWidget(QLabel("Target deck for new cards:"))
        deck_layout.addWidget(self.deck_combo)
        
        self.same_deck_cb = QCheckBox("Use same deck as original note (recommended)")
        self.same_deck_cb.setChecked(True)
        deck_layout.addWidget(self.same_deck_cb)
        
        deck_group.setLayout(deck_layout)
        basic_layout.addWidget(deck_group)
        
        basic_layout.addStretch()
        
        # Tab 2: Field Mapping
        mapping_tab = QWidget()
        mapping_layout = QVBoxLayout(mapping_tab)
        
        field_group = QGroupBox("Field Mapping (Copy data from original to cloze note)")
        field_layout = QVBoxLayout()
        
        # Thêm mô tả
        mapping_desc = QLabel("Map source fields from original note to target fields in cloze note:")
        mapping_desc.setWordWrap(True)
        field_layout.addWidget(mapping_desc)
        
        # Tạo bảng với combobox cho target field
        self.field_table = QTableWidget(0, 3)
        self.field_table.setHorizontalHeaderLabels(["Source Field", "Target Field", "Copy"])
        self.field_table.horizontalHeader().setStretchLastSection(True)
        self.field_table.setColumnWidth(0, 150)
        self.field_table.setColumnWidth(1, 150)
        self.field_table.setColumnWidth(2, 50)
        
        field_layout.addWidget(self.field_table)
        
        # Buttons for field mapping
        button_layout = QHBoxLayout()
        self.auto_map_btn = QPushButton("Auto-map Fields")
        self.auto_map_btn.clicked.connect(self.auto_map_fields)
        button_layout.addWidget(self.auto_map_btn)
        
        self.clear_map_btn = QPushButton("Clear Mapping")
        self.clear_map_btn.clicked.connect(self.clear_field_mapping)
        button_layout.addWidget(self.clear_map_btn)
        
        self.load_target_fields_btn = QPushButton("Load Target Model Fields")
        self.load_target_fields_btn.clicked.connect(self.load_target_model_fields)
        button_layout.addWidget(self.load_target_fields_btn)
        
        field_layout.addLayout(button_layout)
        
        field_group.setLayout(field_layout)
        mapping_layout.addWidget(field_group)
        
        # Preview section
        preview_group = QGroupBox("Preview")
        preview_layout = QVBoxLayout()
        
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(True)
        self.preview_text.setMaximumHeight(150)
        preview_layout.addWidget(self.preview_text)
        
        self.update_preview_btn = QPushButton("Update Preview")
        self.update_preview_btn.clicked.connect(self.update_preview)
        preview_layout.addWidget(self.update_preview_btn)
        
        preview_group.setLayout(preview_layout)
        mapping_layout.addWidget(preview_group)
        
        mapping_layout.addStretch()
        
        # Add tabs
        tab_widget.addTab(basic_tab, "Basic Settings")
        tab_widget.addTab(mapping_tab, "Field Mapping")
        
        self.content_layout.addWidget(tab_widget)
        
        # Progress display
        self.progress_label = QLabel("Ready to create cloze notes")
        self.progress_label.setStyleSheet("padding: 5px; background-color: #f0f0f0;")
        self.content_layout.addWidget(self.progress_label)
        
        # Đặt content widget vào scroll area
        scroll_area.setWidget(content_widget)
        
        # Đặt scroll area vào main layout
        main_layout.addWidget(scroll_area)
        
        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        main_layout.addWidget(button_box)
        
        # Đặt kích thước tối đa
        self.setMaximumSize(screen.width(), max_height)
        
        # Kết nối signal để cập nhật preview khi thay đổi
        self.word_field_combo.currentTextChanged.connect(self.update_preview)
        self.sentence_field_combo.currentTextChanged.connect(self.update_preview)
        self.cloze_type_combo.currentIndexChanged.connect(self.update_preview)
        self.replace_all_cb.stateChanged.connect(self.update_preview)
    
    def load_data(self):
        """Load dữ liệu từ note đầu tiên"""
        if not self.note_ids:
            return
        
        col = mw.col
        note = col.get_note(self.note_ids[0])
        
        if note:
            # Load fields cho word và sentence
            self.word_field_combo.clear()
            self.sentence_field_combo.clear()
            
            # Thêm placeholder
            self.word_field_combo.addItem("-- Select Word Field --", "")
            self.sentence_field_combo.addItem("-- Select Sentence Field --", "")
            
            # Thêm tất cả các field
            for field_name in note.keys():
                self.word_field_combo.addItem(field_name, field_name)
                self.sentence_field_combo.addItem(field_name, field_name)
            
            # Setup field mapping table với combobox
            self.setup_field_mapping_with_combobox(note)
            
            # Tải fields của model đích nếu có model được chọn
            self.load_target_model_fields()
            
            # Cập nhật preview
            self.update_preview()
    
    def load_models(self):
        """Load danh sách model"""
        col = mw.col
        self.model_combo.clear()
        
        # Thêm placeholder
        self.model_combo.addItem("-- Select Cloze Model --", "")
        
        # Thêm tất cả model
        for model in col.models.all():
            self.model_combo.addItem(model['name'], model['id'])
        
        # Tìm cloze model
        for i in range(1, self.model_combo.count()):
            model_name = self.model_combo.itemText(i).lower()
            if 'cloze' in model_name:
                self.model_combo.setCurrentIndex(i)
                break
    
    def load_decks(self):
        """Load danh sách deck"""
        col = mw.col
        self.deck_combo.clear()
        
        for deck in col.decks.all():
            self.deck_combo.addItem(deck['name'], deck['id'])
    
    def setup_field_mapping_with_combobox(self, sample_note):
        """Thiết lập field mapping với combobox cho target field"""
        self.field_table.setRowCount(len(sample_note.keys()))
        
        for i, field_name in enumerate(sample_note.keys()):
            # Source field
            source_item = QTableWidgetItem(field_name)
            source_item.setFlags(source_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.field_table.setItem(i, 0, source_item)
            
            # Target field với combobox
            combo = QComboBox()
            combo.setEditable(True)  # Cho phép nhập mới
            combo.addItem("")  # Item trống
            # Các item khác sẽ được thêm sau khi load target model fields
            self.field_table.setCellWidget(i, 1, combo)
            
            # Checkbox để chọn có copy hay không
            checkbox_item = QTableWidgetItem()
            checkbox_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            checkbox_item.setCheckState(Qt.CheckState.Checked)
            self.field_table.setItem(i, 2, checkbox_item)
    
    def on_model_changed(self):
        """Khi model thay đổi, tải lại fields của model đích"""
        self.load_target_model_fields()
    
    def load_target_model_fields(self):
        """Tải fields của model đích vào combobox"""
        model_id = self.model_combo.currentData()
        if not model_id:
            return
        
        col = mw.col
        model = col.models.get(model_id)
        if not model:
            return
        
        # Lưu danh sách fields
        self.target_model_fields = [field['name'] for field in model['flds']]
        
        # Cập nhật combobox trong bảng
        for row in range(self.field_table.rowCount()):
            combo = self.field_table.cellWidget(row, 1)
            if combo:
                current_text = combo.currentText()
                combo.clear()
                combo.addItem("")  # Item trống
                
                # Thêm các field từ model đích
                for field_name in self.target_model_fields:
                    combo.addItem(field_name)
                
                # Đặt lại text cũ nếu còn tồn tại
                if current_text and combo.findText(current_text) >= 0:
                    combo.setCurrentText(current_text)
                else:
                    # Mặc định dùng tên field nguồn
                    source_field = self.field_table.item(row, 0).text()
                    if source_field in self.target_model_fields:
                        combo.setCurrentText(source_field)
                    else:
                        combo.setCurrentText(source_field)
    
    def auto_map_fields(self):
        """Tự động map các field có tên tương tự"""
        for row in range(self.field_table.rowCount()):
            source_field = self.field_table.item(row, 0).text()
            combo = self.field_table.cellWidget(row, 1)
            checkbox_item = self.field_table.item(row, 2)
            
            if combo:
                # Map các field phổ biến
                source_lower = source_field.lower()
                if 'word' in source_lower or 'vocab' in source_lower:
                    target_field = 'OriginalWord'
                elif 'sent' in source_lower or 'example' in source_lower or 'context' in source_lower:
                    target_field = 'OriginalSentence'
                elif 'meaning' in source_lower or 'def' in source_lower:
                    target_field = 'Back Extra'
                elif 'note' in source_lower or 'remark' in source_lower:
                    target_field = 'Back Extra'
                else:
                    target_field = source_field
                
                # Kiểm tra nếu target field có trong model đích
                if target_field in self.target_model_fields:
                    combo.setCurrentText(target_field)
                else:
                    # Cho phép nhập field mới
                    combo.setCurrentText(target_field)
                
                # Check checkbox
                checkbox_item.setCheckState(Qt.CheckState.Checked)
    
    def clear_field_mapping(self):
        """Xóa tất cả field mapping"""
        for row in range(self.field_table.rowCount()):
            combo = self.field_table.cellWidget(row, 1)
            if combo:
                combo.setCurrentText("")
            checkbox_item = self.field_table.item(row, 2)
            checkbox_item.setCheckState(Qt.CheckState.Unchecked)
    
    def update_preview(self):
        """Cập nhật preview của cloze sẽ được tạo"""
        if not self.note_ids:
            return
        
        col = mw.col
        note = col.get_note(self.note_ids[0])
        
        if not note:
            return
        
        word_field = self.word_field_combo.currentData()
        sentence_field = self.sentence_field_combo.currentData()
        
        if not word_field or not sentence_field:
            self.preview_text.setPlainText("Please select both word and sentence fields.")
            return
        
        # Lấy giá trị từ field
        word = ""
        sentence = ""
        
        # Kiểm tra xem field có tồn tại trong note không
        if word_field in note:
            word = note[word_field]
        if sentence_field in note:
            sentence = note[sentence_field]
        
        if not word or not sentence:
            self.preview_text.setPlainText(f"Word or sentence field is empty.\nWord: '{word}'\nSentence: '{sentence}'")
            return
        
        # Tạo preview dựa trên loại cloze
        cloze_type_index = self.cloze_type_combo.currentIndex()
        replace_all = self.replace_all_cb.isChecked()
        
        preview_lines = []
        preview_lines.append("=== ORIGINAL ===")
        preview_lines.append(f"Word: {word}")
        preview_lines.append(f"Sentence: {sentence}")
        preview_lines.append("\n=== CLOZE PREVIEW ===")
        
        if cloze_type_index == 0:  # Hide only word
            import re
            if replace_all:
                preview = sentence.replace(word, f"{{{{c1::{word}}}}}")
            else:
                # Chỉ thay thế lần đầu
                preview = sentence.replace(word, f"{{{{c1::{word}}}}}", 1)
            preview_lines.append(f"Cloze: {preview}")
            preview_lines.append("\nThe word will be hidden in the sentence.")
            
        elif cloze_type_index == 1:  # Hide full sentence with word hint
            preview_lines.append(f"Cloze: {{{{c1::{sentence}}}}}")
            preview_lines.append(f"Hint: The hidden word is: {word}")
            preview_lines.append("\nThe entire sentence will be hidden with a word hint.")
            
        elif cloze_type_index == 2:  # Hide full sentence
            preview_lines.append(f"Cloze: {{{{c1::{sentence}}}}}")
            preview_lines.append("\nThe entire sentence will be hidden.")
        
        self.preview_text.setPlainText("\n".join(preview_lines))
    
    def accept(self):
        """Xử lý khi nhấn OK"""
        # Kiểm tra dữ liệu đầu vào
        word_field = self.word_field_combo.currentData()
        sentence_field = self.sentence_field_combo.currentData()
        
        if not word_field or word_field == "":
            showInfo("Please select a word field (the word to hide).")
            return
        
        if not sentence_field or sentence_field == "":
            showInfo("Please select a sentence field (contains the word).")
            return
        
        model_name = self.model_combo.currentText()
        if model_name == "-- Select Cloze Model --" or not model_name:
            showInfo("Please select a cloze model.")
            return
        
        # Lấy field mapping
        field_mapping = self.get_field_mapping()
        
        # Lấy danh sách các field đích để tạo nếu chưa có
        target_fields_to_create = []
        for target_field in field_mapping.keys():
            if target_field not in self.target_model_fields:
                target_fields_to_create.append(target_field)
        
        # Lấy settings
        self.settings = {
            "model_name": model_name,
            "create_model_if_missing": self.create_model_cb.isChecked(),
            "word_field": word_field,
            "sentence_field": sentence_field,
            "cloze_type": ["word_only", "sentence_with_word", "full_sentence"][self.cloze_type_combo.currentIndex()],
            "replace_all_occurrences": self.replace_all_cb.isChecked(),
            "case_sensitive": self.case_sensitive_cb.isChecked(),
            "preserve_formatting": self.preserve_formatting_cb.isChecked(),
            "target_deck_id": None if self.same_deck_cb.isChecked() else self.deck_combo.currentData(),
            "field_mapping": field_mapping,
            "fields_to_create": target_fields_to_create  # Thêm danh sách field cần tạo
        }
        
        super().accept()
    
    def get_field_mapping(self):
        """Lấy field mapping từ table (chỉ những field được chọn)"""
        mapping = {}
        for row in range(self.field_table.rowCount()):
            source_field = self.field_table.item(row, 0).text()
            combo = self.field_table.cellWidget(row, 1)
            checkbox_item = self.field_table.item(row, 2)
            
            if combo:
                target_field = combo.currentText().strip()
                
                # Chỉ thêm vào mapping nếu checkbox được chọn và có target field
                if (checkbox_item.checkState() == Qt.CheckState.Checked and 
                    source_field and target_field):
                    mapping[target_field] = source_field
        return mapping