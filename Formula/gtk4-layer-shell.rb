class Gtk4LayerShell < Formula
  desc "Library to create panels and overlays with GTK4 on Wayland"
  homepage "https://github.com/wmww/gtk4-layer-shell"
  url "https://github.com/wmww/gtk4-layer-shell/archive/refs/tags/v1.3.0.tar.gz"
  sha256 "1ebb01ab14e98afd1727f68f64981c37bd23305b1f131f5667c02b94cf593192"
  license "MIT"

  depends_on "meson" => :build
  depends_on "ninja" => :build
  depends_on "pkgconf" => :build
  depends_on "gobject-introspection"
  depends_on "gtk4"
  depends_on :linux
  depends_on "wayland"
  depends_on "wayland-protocols"

  def install
    system "meson", "setup", "build", "-Ddocs=false", "-Dexamples=false", "-Dvapi=false", *std_meson_args
    system "meson", "compile", "-C", "build"
    system "meson", "install", "-C", "build"
  end

  test do
    assert_path_exists lib/"libgtk4-layer-shell.so"
    assert_path_exists lib/"girepository-1.0/Gtk4LayerShell-1.0.typelib"
  end
end
