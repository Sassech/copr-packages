# Built via .copr/Makefile (scripts/make-srpm.sh): it resolves the latest
# upstream release tag and prepends %%global commit/upstream_version, and
# provides Source0 plus the vendored crates in Source1 (offline build).
%global forgeurl https://github.com/ViceVerse-cz/Serein
%global srpm_track release
# Upstream only publishes nightly tags (v1.0.0-nightly.YYYYMMDD.N).
%global srpm_tag_pattern ^v?[0-9]+\.[0-9]+\.[0-9]+-nightly\.[0-9]{8}\.[0-9]+$
%global cargo_manifest_dir .
# Upstream ships its own vendor/ with patched path crates ([patch.crates-io]).
%global cargo_vendor_dir cargo-vendor
# btls-sys builds a bundled BoringSSL through CMake, which inherits Fedora's
# -flto=auto CFLAGS; linking those GCC LTO objects into the Rust binary leaves
# hundreds of undefined bssl:: symbols. Keep LTO for Rust, drop it for C/C++.
%global _lto_cflags %{nil}
# Upstream's release profile uses fat LTO with codegen-units=1; together with
# Fedora's -Cdebuginfo=2 the final crate stalls for hours on COPR builders.
# Match upstream's line-tables-only debuginfo (see also CARGO_PROFILE_RPM_LTO).
%global rustflags_debuginfo 1
%{!?commit:%global commit 0000000000000000000000000000000000000000}
%{!?upstream_version:%global upstream_version 0}
%global shortcommit %(c=%{commit}; echo ${c:0:7})

Name:           serein
Version:        %{upstream_version}
Release:        1%{?dist}
Summary:        Native unofficial Discord client

# serein itself is MIT OR Apache-2.0; licenses of the statically linked crates
# are listed in THIRD-PARTY-NOTICES.md, LICENSE.dependencies and
# cargo-vendor.txt.
License:        MIT OR Apache-2.0
URL:            %{forgeurl}
Source0:        %{forgeurl}/archive/%{commit}/Serein-%{commit}.tar.gz
Source1:        %{name}-vendor-%{shortcommit}.tar.xz

ExclusiveArch:  %{rust_arches}

BuildRequires:  cargo-rpm-macros >= 26
BuildRequires:  rust >= 1.100
BuildRequires:  gcc
BuildRequires:  gcc-c++
BuildRequires:  make
BuildRequires:  cmake
BuildRequires:  clang-devel
BuildRequires:  git
BuildRequires:  desktop-file-utils
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(fontconfig)
BuildRequires:  pkgconfig(gstreamer-1.0)
BuildRequires:  pkgconfig(gstreamer-plugins-base-1.0)
BuildRequires:  pkgconfig(gtk4)
BuildRequires:  pkgconfig(libpulse)
BuildRequires:  pkgconfig(vulkan)
BuildRequires:  pkgconfig(wayland-client)
BuildRequires:  pkgconfig(webkitgtk-6.0)
BuildRequires:  pkgconfig(x11)
BuildRequires:  pkgconfig(x11-xcb)
BuildRequires:  pkgconfig(xcursor)
BuildRequires:  pkgconfig(xi)
BuildRequires:  pkgconfig(xkbcommon)
BuildRequires:  pkgconfig(xkbcommon-x11)
BuildRequires:  pkgconfig(xrandr)

# Loaded at runtime through dlopen or the desktop services it talks to, so
# rpmbuild cannot see them (upstream's package.py lists the same set).
Requires:       libvulkan.so.1()(64bit)
Requires:       libEGL.so.1()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libXcursor.so.1()(64bit)
Requires:       libXi.so.6()(64bit)
Requires:       libXrandr.so.2()(64bit)
Requires:       hicolor-icon-theme
Requires:       xdg-desktop-portal
Requires:       gstreamer1-plugins-base
Requires:       gstreamer1-plugins-good
Requires:       gstreamer1-plugins-pipewire
Recommends:     google-noto-color-emoji-fonts
Recommends:     gnome-keyring
Recommends:     gstreamer1-plugins-bad-free
Recommends:     gstreamer1-plugins-libav

%description
Serein is a tiny native Discord client written in Rust, with an egui
interface, for logging in to an existing Discord account. It is unofficial,
experimental and not endorsed by Discord.

%prep
%autosetup -n Serein-%{commit} -p1 -a1
%cargo_prep -v %{cargo_vendor_dir}
# Serein's .cargo/config.toml sets the build-time [env] the bundled SQLite
# reads; %%cargo_prep wipes .cargo/, so put it back in the new [env] section.
sed -i '/^\[env\]/a LIBSQLITE3_FLAGS = "-USQLITE_ENABLE_FTS3 -USQLITE_ENABLE_FTS3_PARENTHESIS -USQLITE_ENABLE_FTS5 -USQLITE_ENABLE_RTREE -USQLITE_ENABLE_DBSTAT_VTAB -USQLITE_ENABLE_STAT4 -USQLITE_SOUNDEX"' \
    .cargo/config.toml
# Wire vendored git dependencies (if any) next to crates.io.
awk '/^\[source\./ { keep = ($0 !~ /^\[source\.(crates-io|vendored-sources)\]$/) } keep' \
    %{cargo_vendor_dir}/vendor-config.toml >> .cargo/config.toml
# Executable .rs files starting with "#![" break brp-mangle-shebangs.
find %{cargo_vendor_dir} -type f -name "*.rs" -perm /111 -exec chmod a-x {} +

%build
# Same as upstream's `cargo xtask package`: the release build without the
# development-data default feature.
# Thin LTO keeps cross-crate optimization while staying within builder limits.
export CARGO_PROFILE_RPM_LTO=thin
%cargo_build -- -p serein --no-default-features
%{cargo_license_summary}
%{cargo_license} > LICENSE.dependencies
%{cargo_vendor_manifest}

%install
install -Dpm0755 target/rpm/serein %{buildroot}%{_bindir}/serein
install -Dpm0644 packaging/linux/serein.desktop \
    %{buildroot}%{_datadir}/applications/cz.viceverse.serein.desktop
for icon in packaging/linux/hicolor/*/apps/*; do
    size="$(basename "$(dirname "$(dirname "$icon")")")"
    install -Dpm0644 "$icon" "%{buildroot}%{_datadir}/icons/hicolor/${size}/apps/$(basename "$icon")"
done
# Same license tree upstream's package.py installs under share/doc/serein.
mkdir -p %{buildroot}%{_datadir}/licenses/serein/licenses
install -pm0644 THIRD_PARTY_NOTICES.md %{buildroot}%{_datadir}/licenses/serein/
cp -a assets/licenses/. %{buildroot}%{_datadir}/licenses/serein/licenses/
install -pm0644 assets/fonts/*-OFL.txt assets/fonts/NotoSansCJK-LICENSE.txt \
    %{buildroot}%{_datadir}/licenses/serein/licenses/
install -pm0644 assets/twemoji/LICENSE-GRAPHICS \
    %{buildroot}%{_datadir}/licenses/serein/licenses/Twemoji-CC-BY-4.0.txt
install -pm0644 assets/twemoji/LICENSE-UNICODE \
    %{buildroot}%{_datadir}/licenses/serein/licenses/Unicode-LICENSE.txt
install -pm0644 assets/icons/LICENSE \
    %{buildroot}%{_datadir}/licenses/serein/licenses/Phosphor-Icons-MIT.txt
install -pm0644 assets/icons/LICENSE-SIMPLE-ICONS \
    %{buildroot}%{_datadir}/licenses/serein/licenses/Simple-Icons-CC0.txt
install -pm0644 assets/sounds/README.md \
    %{buildroot}%{_datadir}/licenses/serein/licenses/notification-sounds.md

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/cz.viceverse.serein.desktop

%files
%license LICENSE-MIT LICENSE-APACHE
%doc README.md
%{_datadir}/licenses/serein/THIRD_PARTY_NOTICES.md
%{_datadir}/licenses/serein/licenses
%{_bindir}/serein
%{_datadir}/applications/cz.viceverse.serein.desktop
%{_datadir}/icons/hicolor/*/apps/serein*

%changelog
