//! Test environment-dependent paths in child processes, never the desktop HOME.
use std::path::PathBuf;
use std::process::Command;

#[test]
fn xdg_paths_probe() {
    let Some(expected) = std::env::var_os("JUH_TEST_EXPECT_CONFIG") else {
        return;
    };
    let expected = PathBuf::from(expected);
    assert_eq!(juhradiald::profiles::get_config_dir(), expected);
    assert_eq!(
        juhradiald::config::Config::default_config_dir(),
        Some(expected.clone())
    );
    assert_eq!(
        juhradiald::profiles::get_profiles_path(),
        expected.join("profiles.json")
    );
}

#[test]
fn config_and_profiles_agree_for_all_xdg_values() {
    let home = tempfile::tempdir().unwrap();
    let custom = home.path().join("custom config");
    for value in [None, Some(""), Some("relative"), custom.to_str()] {
        let expected = match value {
            Some(path) if std::path::Path::new(path).is_absolute() => PathBuf::from(path),
            _ => home.path().join(".config"),
        }
        .join("juhradial");
        let mut child = Command::new(std::env::current_exe().unwrap());
        child
            .args(["--exact", "xdg_paths_probe", "--nocapture"])
            .env("HOME", home.path())
            .env("JUH_TEST_EXPECT_CONFIG", expected)
            .env_remove("XDG_CONFIG_HOME");
        if let Some(value) = value {
            child.env("XDG_CONFIG_HOME", value);
        }
        let output = child.output().unwrap();
        assert!(
            output.status.success(),
            "XDG_CONFIG_HOME={value:?}: {} {}",
            String::from_utf8_lossy(&output.stdout),
            String::from_utf8_lossy(&output.stderr)
        );
    }
    assert_eq!(std::fs::read_dir(home.path()).unwrap().count(), 0);
}
