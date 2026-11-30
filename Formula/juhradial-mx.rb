class JuhradialMx < Formula
  include Language::Python::Virtualenv

  desc "Radial menu and hardware controls for Logitech MX mice on Linux"
  homepage "https://github.com/JuhLabs/juhradial-mx"
  url "https://github.com/zany130/juhradial-mx/archive/ea773d51110c4bf56595a271b97ab750c0e2adf3.tar.gz"
  version "0.4.5-beta.7"
  sha256 "9b3d5c5f5a111ba5b97bce757df9fc339c8f3b47f97f5b4c8a574fe240cfa58a"
  license "GPL-3.0-or-later"
  revision 3

  depends_on "rust" => :build
  depends_on "certifi"
  depends_on "cryptography"
  depends_on "glib"
  depends_on "gtk4"
  depends_on "libadwaita"
  depends_on "libnotify"
  depends_on "libx11"
  depends_on :linux
  depends_on "pulseaudio"
  depends_on "py3cairo"
  depends_on "pygobject3"
  depends_on "pyqt"
  depends_on "python@3.15"
  depends_on "qtdeclarative"
  depends_on "qtsvg"
  depends_on "qtwayland"
  depends_on "wl-clipboard"
  depends_on "xclip"
  depends_on "xdotool"
  depends_on "zany130/juhradial-dev/gtk4-layer-shell"
  depends_on "zany130/juhradial-dev/playerctl"
  depends_on "zany130/juhradial-dev/ydotool"

  resource "charset-normalizer" do
    url "https://files.pythonhosted.org/packages/c2/c3/cae6d3bdefd96a941ffc247c714ac4babc488a69012e11c058f6c17c6c47/charset_normalizer-3.5.3.tar.gz"
    sha256 "a250888753faa289e2997962fbb17c4960cbdb58575533ca6fceee68c224bdff"
  end

  resource "idna" do
    url "https://files.pythonhosted.org/packages/f5/08/8eea9d4b8302028f3abb2c0813953f7aec26d33b7a8960ed760e65ff29fa/idna-3.20.tar.gz"
    sha256 "a7db850025b95ded1eae8a46181a1a6c56c92c96f0e2b005d9ff8dc0210cab44"
  end

  resource "urllib3" do
    url "https://files.pythonhosted.org/packages/e3/05/b17359e1cefb4f909b5e40b1b90a496d987258916dbbf88e842c729f510e/urllib3-2.8.0.tar.gz"
    sha256 "63bf2ead4c879426ebf22ef2a781eeb4aa3b4ae798a0435506f8687fd5bb9b63"
  end

  resource "requests" do
    url "https://files.pythonhosted.org/packages/ac/c3/e2a2b89f2d3e2179abd6d00ebd70bff6273f37fb3e0cc209f48b39d00cbf/requests-2.34.2.tar.gz"
    sha256 "f288924cae4e29463698d6d60bc6a4da69c89185ad1e0bcc4104f584e960b9ed"
  end

  resource "ifaddr" do
    url "https://files.pythonhosted.org/packages/e8/ac/fb4c578f4a3256561548cd825646680edcadb9440f3f68add95ade1eb791/ifaddr-0.2.0.tar.gz"
    sha256 "cc0cbfcaabf765d44595825fb96a99bb12c79716b73b44330ea38ee2b0c4aed4"
  end

  resource "zeroconf" do
    url "https://files.pythonhosted.org/packages/d6/dd/b1eb6a87dc0376289fb78c13231c4702797da49dd0da062c5d46a4cff865/zeroconf-0.154.0.tar.gz"
    sha256 "830315497af9bbd75924c2218cd3b64f0bde0e808ee316aabb5d9288836c0c43"
  end

  # Shared XDG source revision; keep the small Rust follow-up inline until upstreamed.
  patch :DATA

  def install
    ENV["CARGO_BUILD_JOBS"] = "4"
    system "cargo", "install", *std_cargo_args(path: "daemon", root: libexec)
    system "cargo", "test", "--locked", "--manifest-path", "crates/mx-keypad/Cargo.toml"
    mv libexec/"bin/juhradiald", libexec/"bin/juhradiald-real"

    venv = virtualenv_create(libexec, "python3.15", system_site_packages: false)
    ENV["SKIP_CYTHON"] = "1" # Zeroconf's supported pure-Python implementation.
    resources.each { |resource| venv.pip_install resource }

    app = libexec/"share/juhradial"
    app.install Dir["overlay/*.py"], "overlay/flow", "overlay/locales", "assets"
    app.install "settings-qt"
    cp_r app/"settings-qt/assets/wheels", app/"assets/wheels"
    (app/"scripts").install "scripts/juhradial-mx.sh"
    (app/"homebrew").mkpath
    cp_r (tap.path/"packaging/homebrew").children, app/"homebrew"

    # Internal UI launches need the formula's interpreter, not the host Python.
    inreplace app/"overlay_actions.py" do |s|
      s.sub! "import os\n", "import os\nimport sys\n"
      s.gsub! '["python3",', "[sys.executable,"
      s.sub! '"python3 " + os.path.join', 'sys.executable + " " + os.path.join'
    end
    %w[settings_page_settings.py settings_page_flow.py].each do |file|
      inreplace app/file do |s|
        s.sub! "import json\n", "import json\nimport sys\n"
        s.gsub! '["python3",', "[sys.executable,"
      end
    end
    # Installing a package must not opt its user into login startup.
    inreplace app/"settings_config.py", '"start_at_login": True', '"start_at_login": False'
    inreplace app/"settings-qt/bridge/backend.py", '"start_at_login": True', '"start_at_login": False'

    common = <<~SH
      export PYTHONNOUSERSITE=1
      unset PYTHONHOME PYTHONPATH QT_PLUGIN_PATH QML2_IMPORT_PATH GI_TYPELIB_PATH
      export PATH="#{opt_bin}:#{HOMEBREW_PREFIX}/bin:$PATH"
      export YDOTOOL_SOCKET="${YDOTOOL_SOCKET:-${XDG_RUNTIME_DIR}/juhradial-ydotool.sock}"
    SH
    python = "#{libexec}/bin/python3.15 -s"
    helper = formula_opt_bin("zany130/juhradial-dev/ydotool")/"ydotoold"
    commands = {
      "juhradial-mx"       => "/bin/sh #{app}/homebrew/overlay.sh #{libexec}/bin/python3.15 #{app}",
      "juhradial-settings" => "/bin/sh #{app}/homebrew/settings.sh #{libexec}/bin/python3.15 #{app}",
      "juhradial-desktop"  => "#{python} #{app}/homebrew/desktop.py #{opt_share}",
      "juhradial-python"   => python,
      "juhradiald"         => "#{python} #{app}/homebrew/daemon-session.py #{libexec}/bin/juhradiald-real #{helper}",
    }
    commands.each do |name, command|
      (bin/name).write <<~SH
        #!/bin/sh
        #{common}
        exec #{command} "$@"
      SH
      chmod 0755, bin/name
    end

    (share/"applications").install "packaging/juhradial-mx.desktop", "packaging/org.kde.juhradialmx.settings.desktop"
    inreplace share/"applications/juhradial-mx.desktop", "Exec=juhradial-mx", "Exec=#{opt_bin}/juhradial-mx"
    inreplace share/"applications/org.kde.juhradialmx.settings.desktop", "Exec=juhradial-settings",
"Exec=#{opt_bin}/juhradial-settings"
    (share/"applications/juhradial-mx.desktop").append_lines "NoDisplay=true"
    (share/"icons/hicolor/scalable/apps").mkpath
    cp app/"assets/juhradial-mx.svg", share/"icons/hicolor/scalable/apps"
    (share/"applications").glob("*.desktop").each do |desktop|
      inreplace desktop, "Icon=juhradial-mx", "Icon=#{opt_share}/icons/hicolor/scalable/apps/juhradial-mx.svg"
      inreplace desktop, "Name=JuhRadial MX", "Name=JuhRadial MX (Homebrew)"
    end
    (share/"metainfo").install "packaging/org.juhlabs.JuhRadialMX.metainfo.xml"
    # Reference-only host rules. brew install must never copy these into /etc.
    (pkgshare/"udev").install "packaging/udev/70-juhradialmx-uaccess.rules", "packaging/udev/60-ydotool-uinput.rules"
    unit = buildpath/"packaging/systemd/juhradialmx-daemon.service"
    inreplace unit, "/usr/local/bin/juhradiald", (opt_bin/"juhradiald").to_s
    prefix.install unit
  end

  service do
    name linux: "juhradialmx-daemon"
  end

  def caveats
    <<~EOS
      This is a Linux desktop application. Do not start another installation concurrently.
      Use `brew services start zany130/juhradial-dev/juhradial-mx` for the daemon.
      Launch `juhradial-mx` for the overlay and `juhradial-settings` for settings.
      Login overlay startup is opt-in in Settings. Services do not install udev rules.
      Desktop files and reference udev rules are under #{share}.
      See packaging/homebrew/README.md in the development tap for desktop registration,
      device access, upgrades and removal. Never run brew services with sudo.
    EOS
  end

  test do
    ENV.delete "DISPLAY"
    ENV.delete "WAYLAND_DISPLAY"
    assert_match "0.4.5-beta.7", shell_output("#{bin}/juhradiald --version")
    output = shell_output("#{bin}/juhradial-python #{libexec}/share/juhradial/homebrew/check-runtime.py")
    assert_match "PyQt6.QtQml", output
    assert_match libexec.to_s, output
    system bin/"juhradial-python", "-m", "compileall", "-q", libexec/"share/juhradial"
  end
end

__END__
diff --git a/daemon/src/profiles.rs b/daemon/src/profiles.rs
index 687efca..df45bd8 100644
--- a/daemon/src/profiles.rs
+++ b/daemon/src/profiles.rs
@@ -269 +269,2 @@ pub mod direction {
-/// Respects XDG_CONFIG_HOME if set, otherwise uses ~/.config/
+/// Uses the same absolute-XDG validation as config.json. Empty or relative
+/// XDG_CONFIG_HOME values fall back to ~/.config/.
@@ -271,12 +272,2 @@ pub fn get_config_dir() -> PathBuf {
-    // Check XDG_CONFIG_HOME first (Task 2.3)
-    if let Ok(xdg_config) = std::env::var("XDG_CONFIG_HOME") {
-        return PathBuf::from(xdg_config).join(CONFIG_DIR_NAME);
-    }
-
-    // Fall back to ~/.config/
-    if let Some(home) = std::env::var_os("HOME") {
-        return PathBuf::from(home).join(".config").join(CONFIG_DIR_NAME);
-    }
-
-    // Last resort fallback
-    PathBuf::from(".config").join(CONFIG_DIR_NAME)
+    crate::config::Config::default_config_dir()
+        .unwrap_or_else(|| PathBuf::from(".config").join(CONFIG_DIR_NAME))
diff --git a/daemon/tests/xdg_paths.rs b/daemon/tests/xdg_paths.rs
new file mode 100644
index 0000000..f0472ce
--- /dev/null
+++ b/daemon/tests/xdg_paths.rs
@@ -0,0 +1,50 @@
+//! Test environment-dependent paths in child processes, never the desktop HOME.
+use std::path::PathBuf;
+use std::process::Command;
+
+#[test]
+fn xdg_paths_probe() {
+    let Some(expected) = std::env::var_os("JUH_TEST_EXPECT_CONFIG") else {
+        return;
+    };
+    let expected = PathBuf::from(expected);
+    assert_eq!(juhradiald::profiles::get_config_dir(), expected);
+    assert_eq!(
+        juhradiald::config::Config::default_config_dir(),
+        Some(expected.clone())
+    );
+    assert_eq!(
+        juhradiald::profiles::get_profiles_path(),
+        expected.join("profiles.json")
+    );
+}
+
+#[test]
+fn config_and_profiles_agree_for_all_xdg_values() {
+    let home = tempfile::tempdir().unwrap();
+    let custom = home.path().join("custom config");
+    for value in [None, Some(""), Some("relative"), custom.to_str()] {
+        let expected = match value {
+            Some(path) if std::path::Path::new(path).is_absolute() => PathBuf::from(path),
+            _ => home.path().join(".config"),
+        }
+        .join("juhradial");
+        let mut child = Command::new(std::env::current_exe().unwrap());
+        child
+            .args(["--exact", "xdg_paths_probe", "--nocapture"])
+            .env("HOME", home.path())
+            .env("JUH_TEST_EXPECT_CONFIG", expected)
+            .env_remove("XDG_CONFIG_HOME");
+        if let Some(value) = value {
+            child.env("XDG_CONFIG_HOME", value);
+        }
+        let output = child.output().unwrap();
+        assert!(
+            output.status.success(),
+            "XDG_CONFIG_HOME={value:?}: {} {}",
+            String::from_utf8_lossy(&output.stdout),
+            String::from_utf8_lossy(&output.stderr)
+        );
+    }
+    assert_eq!(std::fs::read_dir(home.path()).unwrap().count(), 0);
+}
