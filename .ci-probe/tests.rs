use usvg::fontdb::{Database, ID, Source};

fn fixture() -> (Database, ID, ID) {
    let mut db = Database::new();
    db.load_font_data(include_bytes!("probe.ttc").to_vec());
    assert_eq!(db.faces().count(), 2);
    let alpha = db.faces().find(|f| f.index == 0).unwrap().id;
    let emoji = db.faces().find(|f| f.index == 1).unwrap().id;
    (db, alpha, emoji)
}

#[test]
fn respects_collection_indices_and_missing_characters() {
    let (db, alpha, emoji) = fixture();
    assert!(font_has_char(&db, alpha, 'A'));
    assert!(!font_has_char(&db, alpha, '😀'));
    assert!(font_has_char(&db, emoji, '😀'));
    assert!(!font_has_char(&db, emoji, 'A'));
    assert!(!font_has_char(&db, emoji, 'B'));
}

#[test]
fn skips_missing_glyphs_and_faces_already_tried() {
    let (db, _, emoji) = fixture();
    let families = ["ProbeAlpha", "ProbeEmoji"];
    assert_eq!(select_emoji_font('😀', &[], &db, &families), Some(emoji));
    assert_eq!(select_emoji_font('😀', &[emoji], &db, &families), None);
    assert_eq!(select_emoji_font('B', &[], &db, &families), None);
}

#[test]
fn rejects_bad_data_invalid_indices_and_removed_faces() {
    let (mut db, alpha, _) = fixture();
    let mut bad = db.face(alpha).unwrap().clone();
    bad.id = ID::dummy();
    bad.index = 9;
    let out_of_range = db.push_face_info(bad.clone());
    assert!(!font_has_char(&db, out_of_range, 'A'));
    bad.index = 0;
    bad.source = Source::Binary(std::sync::Arc::new(vec![0u8; 3]));
    let broken = db.push_face_info(bad);
    assert!(!font_has_char(&db, broken, 'A'));
    db.remove_face(alpha);
    assert!(!font_has_char(&db, alpha, 'A'));
}

#[test]
fn svg_fallback_renders_the_same_pixels_as_the_explicit_face() {
    use std::sync::{Arc, atomic::{AtomicBool, Ordering}};
    let (db, _, emoji) = fixture();
    let used = Arc::new(AtomicBool::new(false));
    let observed = used.clone();
    let mut options = usvg::Options {
        fontdb: Arc::new(db),
        ..Default::default()
    };
    options.font_resolver.select_fallback = Box::new(move |ch, tried, db| {
        let id = select_emoji_font(ch, tried, db.as_ref(), &["ProbeAlpha", "ProbeEmoji"]);
        if ch == '😀' && id == Some(emoji) {
            observed.store(true, Ordering::SeqCst);
        }
        id
    });
    let render = |family: &str| {
        let svg = format!(
            r#"<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64"><text x="4" y="52" font-size="48" font-family="{family}">😀</text></svg>"#
        );
        let tree = usvg::Tree::from_data(svg.as_bytes(), &options).unwrap();
        let mut pixels = resvg::tiny_skia::Pixmap::new(64, 64).unwrap();
        resvg::render(&tree, resvg::tiny_skia::Transform::identity(), &mut pixels.as_mut());
        pixels
    };
    let fallback = render("ProbeAlpha");
    assert!(used.load(Ordering::SeqCst), "fallback did not select the second face");
    let explicit = render("ProbeEmoji");
    assert!(explicit.data().chunks_exact(4).any(|p| p[3] > 0));
    assert!(fallback.data() == explicit.data(), "SVG pixels differ");
}

#[cfg(windows)]
#[test]
fn windows_segoe_coverage() {
    let dir = std::path::PathBuf::from(std::env::var_os("WINDIR").unwrap()).join("Fonts");
    let mut db = Database::new();
    for file in ["seguiemj.ttf", "seguisym.ttf"] {
        let bytes = std::fs::read(dir.join(file)).unwrap_or_else(|e| panic!("{file}: {e}"));
        db.load_font_data(bytes);
    }
    let families = ["Segoe UI Emoji", "Segoe UI Symbol"];
    let emoji = select_emoji_font('😀', &[], &db, &families).expect("Segoe UI Emoji");
    let symbol = select_emoji_font('★', &[], &db, &families[1..]).expect("Segoe UI Symbol");
    assert_ne!(emoji, symbol);
    assert!(font_has_char(&db, emoji, '😀'));
    assert!(font_has_char(&db, symbol, '★'));
    assert_eq!(select_emoji_font('\u{10ffff}', &[], &db, &families), None);
}
