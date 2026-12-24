//! Types sentences into TaigiKeyboard's desktop core and prints what a text field would then hold.
//!
//! One argument, JSON: {"dictionaries", "data" (an empty folder), "platform", "settings", "confirm"}. Prints {"ready"},
//! then for each line of keys on stdin one line of JSON. The confirm key is pressed until nothing composes; no
//! candidate is ever chosen. Learned words stay for the next line: runner/engine.py starts one process per scored sentence.

use std::path::PathBuf;
use std::sync::Arc;
use std::time::Instant;

use taigi_desktop_core::composing::{ContextToken, SystemClock};
use taigi_desktop_core::keys::{KeyEventSnapshot, KeyModifiers};
use taigi_desktop_core::platform::DesktopPlatform;
use taigi_desktop_core::runtime::{DesktopRuntime, RuntimeParts};
use taigi_desktop_core::session::{begin_session, process_key, Emit, EngineState, SurroundingCursor};
use taigi_desktop_core::settings::{SettingsDocument, StaticSettingsProvider};

const TOKEN: ContextToken = ContextToken(1);
const CONFIRM_LIMIT: usize = 60;

struct Field {
    runtime: DesktopRuntime,
    state: EngineState,
    text: String,
    preedit: String,
}

impl Field {
    fn press(&mut self, key: &str) {
        let length = self.text.chars().count();
        self.state.surrounding = SurroundingCursor::from_surrounding(&self.text, length, length);
        self.state.text_before_caret = self.state.surrounding.to_text_before_caret();
        let snapshot = KeyEventSnapshot::text(key, KeyModifiers::NONE);
        let reply = process_key(&self.runtime, TOKEN, &mut self.state, &snapshot);
        for emit in reply.emits {
            match emit {
                Emit::Preedit { text, .. } => self.preedit = text,
                Emit::ClearPreedit => self.preedit.clear(),
                Emit::Commit(text) => self.text.push_str(&text),
                Emit::DeleteSurrounding { offset, count } => {
                    assert_eq!(offset, -(count as i32), "only the text before the caret can go");
                    for _ in 0..count {
                        self.text.pop();
                    }
                }
                _ => {}
            }
        }
        if !reply.handled {
            self.text.push_str(key);
        }
    }
}

fn main() {
    let argument = std::env::args().nth(1).expect("one argument; see the top of main.rs");
    let given: serde_json::Value = serde_json::from_str(&argument).expect("JSON");
    let text = |name: &str| given[name].as_str().unwrap_or_else(|| panic!("no {name}")).to_owned();
    let platform = match text("platform").as_str() {
        "macos" => DesktopPlatform::MacOS,
        "windows" => DesktopPlatform::Windows,
        "linux" => DesktopPlatform::Linux,
        other => panic!("no platform {other}"),
    };
    let settings = SettingsDocument::from_json(&format!("{{\"values\":{}}}", given["settings"])).expect("settings");
    let (dictionaries, confirm) = (PathBuf::from(text("dictionaries")), text("confirm"));
    let runtime = DesktopRuntime::new(RuntimeParts {
        settings: Arc::new(StaticSettingsProvider::new(settings)),
        settings_store: None,
        data_directory: Some(PathBuf::from(text("data"))),
        dictionaries: Box::new(move || Some(dictionaries.clone())),
        dictionary_version: 1,
        system_locale: Box::new(|| "zh-Hant-TW".to_owned()),
        platform,
        clock: Arc::new(SystemClock),
    });
    let lexicon = runtime.prepare_for_first_key().lexicon.expect("the dictionaries did not load");
    let state = EngineState { can_delete_surrounding: true, ..EngineState::default() };
    let mut field = Field { runtime, state, text: String::new(), preedit: String::new() };
    begin_session(&field.runtime, &mut field.state);
    println!("{}", serde_json::json!({"ready": true, "engine": format!("{} words", lexicon.dictionary_record_count)}));

    for keys in std::io::stdin().lines() {
        field.text.clear();
        let keys = keys.expect("stdin");
        // A line that starts with `?` asks for the candidates of its keys, which are then given up.
        if let Some(asked) = keys.strip_prefix('?') {
            asked.chars().for_each(|key| field.press(&key.to_string()));
            let candidates: Vec<String> = field.state.candidates.cells().into_iter().map(|cell| cell.text).collect();
            let mut left = asked.chars().count() + 1;
            while !field.preedit.is_empty() && left > 0 {
                field.press("\u{7F}");
                left -= 1;
            }
            assert!(field.preedit.is_empty(), "{asked}: still composing {}", field.preedit);
            println!("{}", serde_json::json!({"candidates": candidates}));
            continue;
        }
        let mut times = Vec::new();
        for key in keys.chars() {
            let start = Instant::now();
            field.press(&key.to_string());
            times.push(start.elapsed().as_nanos() as f64 / 1000.0);
        }
        let shown = field.preedit.clone();
        let mut presses = 0;
        while presses < CONFIRM_LIMIT {
            let before = (field.text.clone(), field.preedit.clone());
            field.press(&confirm);
            presses += 1;
            if field.preedit.is_empty() || before == (field.text.clone(), field.preedit.clone()) {
                break;
            }
        }
        println!(
            "{}",
            serde_json::json!({"output": field.text, "left": field.preedit, "shown": shown, "presses": presses, "key_us": times})
        );
    }
}
