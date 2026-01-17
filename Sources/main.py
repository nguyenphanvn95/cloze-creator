from aqt import mw
from aqt.qt import *
from aqt.utils import showInfo, tooltip
from aqt.operations import QueryOp
import re
from .dialog import ClozeCreatorDialog

class ClozeCreatorAddon:
    def __init__(self):
        self.setup_menu()
        
    def setup_menu(self):
        """Thêm menu vào Anki"""
        action = QAction("Cloze Creator", mw)
        action.triggered.connect(self.show_dialog_from_main)
        mw.form.menuTools.addAction(action)
        print("=== Cloze Creator: Added to Tools menu ===")
    
    def setup_browser_menu(self, browser):
        """Thêm vào menu context của browser"""
        try:
            # Kiểm tra xem đã thêm action chưa
            for action in browser.form.menuEdit.actions():
                if action.text() and "Create Cloze from Note" in action.text():
                    print("=== Cloze Creator: Action already exists in menu ===")
                    return
            
            # Tạo action mới
            action = QAction("Create Cloze from Note...", browser)
            action.triggered.connect(lambda: self.show_dialog_from_browser(browser))
            
            # Thêm vào menu Edit (sau "Select All")
            browser.form.menuEdit.addAction(action)
            
            # Thêm separator
            browser.form.menuEdit.insertSeparator(action)
            
            print("=== Cloze Creator: Added to browser Edit menu ===")
            
        except Exception as e:
            print(f"=== Cloze Creator: Error adding to browser menu: {e} ===")
    
    def show_dialog_from_main(self):
        """Hiển thị dialog từ menu chính"""
        showInfo("Please select notes in the browser first, then use the menu in Browser > Edit.")
    
    def show_dialog_from_browser(self, browser):
        """Hiển thị dialog từ browser"""
        try:
            selected_notes = browser.selectedNotes()
            if not selected_notes:
                showInfo("Please select at least one note.")
                return
            
            print(f"=== Cloze Creator: Showing dialog for {len(selected_notes)} notes ===")
            
            dialog = ClozeCreatorDialog(mw, selected_notes, browser)
            if dialog.exec():
                self.process_notes(dialog.settings, selected_notes, browser)
                
        except Exception as e:
            print(f"=== Cloze Creator: Error showing dialog: {e} ===")
            import traceback
            traceback.print_exc()
            showInfo(f"Error: {str(e)}")
    
    def process_notes(self, settings, note_ids, browser=None):
        """Xử lý tạo cloze từ các note"""
        def on_success(result):
            if result:
                created_count, search_string = result
                tooltip(f"Created {created_count} cloze notes successfully!")
                
                # Hiển thị kết quả trong browser
                if browser and search_string:
                    browser.search_for(search_string)
                    browser.model.reset()
        
        def operation(col):
            return self.create_cloze_notes(col, settings, note_ids)
        
        op = QueryOp(
            parent=mw,
            op=operation,
            success=on_success
        )
        
        op.with_progress("Creating cloze notes...").run_in_background()
    
    def create_cloze_notes(self, col, settings, note_ids):
        """Tạo cloze notes từ note IDs"""
        from anki.notes import Note
        
        created_notes = []
        
        # Lấy hoặc tạo model cloze
        model = self.get_or_create_cloze_model(col, settings)
        if not model:
            return 0, ""
        
        # Tạo các field mới nếu cần
        fields_to_create = settings.get("fields_to_create", [])
        if fields_to_create:
            self.create_missing_fields(col, model, fields_to_create)
        
        for note_id in note_ids:
            try:
                # Lấy note gốc
                original_note = col.get_note(note_id)
                if not original_note:
                    continue
                
                # Tạo note mới
                new_note = Note(col, model)

                # Xác định deck đích.
                # LƯU Ý: Note mới chưa có card cho tới khi được thêm vào collection,
                # nên không được truy cập new_note.cards()[0] ở đây.
                # Nếu user chọn "same deck" thì lấy deck của card đầu tiên của note gốc.
                deck_id = settings.get("target_deck_id")
                if not deck_id:
                    cards = original_note.cards()
                    deck_id = cards[0].did if cards else col.decks.default()['id']
                
                # Sao chép dữ liệu field
                self.copy_field_data(original_note, new_note, settings.get("field_mapping", {}))
                
                # Xử lý cloze sentence với word và sentence field
                self.process_cloze_sentence_with_fields(new_note, settings, original_note)
                
                # Thêm note
                card_count = col.add_note(new_note, deck_id)
                # Cloze note sẽ không tạo card nếu field dùng cho cloze trong template trống
                # hoặc không có markup {{c1::...}}.
                if card_count:
                    created_notes.append(new_note.id)
                else:
                    print(
                        f"Cloze Creator: Note {note_id} was added but no cards were generated. "
                        f"Check that the target model's template uses the field we write the cloze into."
                    )
                
            except Exception as e:
                print(f"Error creating cloze note {note_id}: {str(e)}")
                continue
        
        # Tạo search string để hiển thị kết quả
        search_string = ""
        if created_notes:
            search_string = "nid:" + " or nid:".join(str(nid) for nid in created_notes)
        
        return len(created_notes), search_string
    
    def create_missing_fields(self, col, model, fields_to_create):
        """Tạo các field còn thiếu trong model"""
        existing_fields = {field['name'] for field in model['flds']}
        
        for field_name in fields_to_create:
            if field_name and field_name not in existing_fields:
                try:
                    # Tạo field mới
                    new_field = col.models.new_field(field_name)
                    col.models.add_field(model, new_field)
                    existing_fields.add(field_name)
                    print(f"Created new field: {field_name}")
                except Exception as e:
                    print(f"Error creating field {field_name}: {e}")
        
        # Lưu model
        col.models.save(model)
    
    def get_or_create_cloze_model(self, col, settings):
        """Lấy hoặc tạo cloze model"""
        model_name = settings.get("model_name", "Cloze")
        create_if_missing = settings.get("create_model_if_missing", True)
        
        # Tìm model cloze
        model = col.models.by_name(model_name)
        
        if not model and create_if_missing:
            # Tạo model cloze mới
            model = col.models.new(model_name)
            model['type'] = 1  # Cloze type
            
            # Thêm các field mặc định
            fields = ["Text", "Back Extra", "cloze_sentence", "OriginalWord", "OriginalSentence"]
            for field_name in fields:
                field = col.models.new_field(field_name)
                col.models.add_field(model, field)
            
            # Tạo template
            template = col.models.new_template("Cloze")
            template['qfmt'] = "{{cloze:Text}}"
            template['afmt'] = "{{cloze:Text}}<br>{{Back Extra}}<br><hr><small>Original word: {{OriginalWord}}<br>Original sentence: {{OriginalSentence}}</small>"
            col.models.add_template(model, template)
            
            # Thêm model
            col.models.add(model)
            col.models.save(model)
            print(f"Created new cloze model: {model_name}")
        
        return model
    
    def copy_field_data(self, source_note, target_note, field_mapping):
        """Sao chép dữ liệu giữa các field"""
        for target_field, source_field in field_mapping.items():
            if source_field in source_note:
                target_note[target_field] = source_note[source_field]
    
    def process_cloze_sentence_with_fields(self, new_note, settings, original_note):
        """Xử lý câu cloze với word field và sentence field"""
        word_field = settings.get("word_field", "")
        sentence_field = settings.get("sentence_field", "")
        cloze_type = settings.get("cloze_type", "word_only")
        
        # Lấy word và sentence từ note gốc
        word = ""
        sentence = ""
        
        if word_field and word_field in original_note:
            word = original_note[word_field]
        if sentence_field and sentence_field in original_note:
            sentence = original_note[sentence_field]
        
        if not word or not sentence:
            return
        
        # Lưu word và sentence gốc
        if 'OriginalWord' in new_note:
            new_note['OriginalWord'] = word
        if 'OriginalSentence' in new_note:
            new_note['OriginalSentence'] = sentence
        
        # Tạo cloze text dựa trên loại cloze
        if cloze_type == "word_only":
            # Chỉ ẩn từ trong câu
            cloze_text = self.create_word_cloze(sentence, word, settings)
        elif cloze_type == "sentence_with_word":
            # Ẩn toàn bộ câu nhưng highlight từ
            cloze_text = self.create_sentence_cloze_with_word(sentence, word, settings)
        elif cloze_type == "full_sentence":
            # Ẩn toàn bộ câu
            cloze_text = f"{{{{c1::{sentence}}}}}"
        else:
            cloze_text = sentence
        
        # Đặt cloze text vào field thích hợp
        self.set_cloze_text(new_note, cloze_text)
    
    def create_word_cloze(self, sentence, word, settings):
        """Tạo cloze chỉ ẩn từ trong câu"""
        replace_all = settings.get("replace_all_occurrences", True)
        case_sensitive = settings.get("case_sensitive", False)
        
        if not case_sensitive:
            # Tìm tất cả các từ không phân biệt hoa thường
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            
            def replace_func(match):
                matched_word = match.group(0)
                return f"{{{{c1::{matched_word}}}}}"
            
            if replace_all:
                return pattern.sub(replace_func, sentence)
            else:
                return pattern.sub(replace_func, sentence, 1)
        else:
            # Phân biệt hoa thường
            if replace_all:
                return sentence.replace(word, f"{{{{c1::{word}}}}}")
            else:
                return sentence.replace(word, f"{{{{c1::{word}}}}}", 1)
    
    def create_sentence_cloze_with_word(self, sentence, word, settings):
        """Tạo cloze ẩn toàn bộ câu nhưng highlight từ"""
        # Trước tiên tạo cloze cho toàn bộ câu
        full_cloze = f"{{{{c1::{sentence}}}}}"
        
        # Sau đó thêm highlight cho từ (dùng HTML)
        highlighted_word = f'<span style="color: blue; font-weight: bold;">{word}</span>'
        
        # Trả về cả cloze và giải thích
        return f"{full_cloze}<br><br><i>Hint: The hidden word is {highlighted_word}</i>"
    
    def set_cloze_text(self, new_note, cloze_text):
        """Đặt cloze text vào field thích hợp"""
        # Ưu tiên field 'Text' (thường là field mặc định của Cloze note type).
        # Nếu model custom dùng 'cloze_sentence' thì mới ghi vào đó.
        if 'Text' in new_note:
            new_note['Text'] = cloze_text
        elif 'cloze_sentence' in new_note:
            new_note['cloze_sentence'] = cloze_text