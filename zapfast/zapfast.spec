# Built via .copr/Makefile (scripts/make-srpm.sh): it resolves the latest
# upstream release tag and prepends %%global commit/upstream_version, and
# provides Source0 plus the vendored crates in Source1 (offline build).
%global forgeurl https://github.com/crmne/zapfast
%global srpm_track release
%global cargo_manifest_dir .
%{!?commit:%global commit 0000000000000000000000000000000000000000}
%{!?upstream_version:%global upstream_version 0}
%global shortcommit %(c=%{commit}; echo ${c:0:7})

# ring compiles its own C, and LTO objects in its archive leave the link
# without ring_core_* symbols (same as upstream's spec).
%global _lto_cflags %{nil}
# The binary is stripped of its source paths in the upstream build; debuginfo
# would only carry them back.
%global debug_package %{nil}

Name:           zapfast
Version:        %{upstream_version}
Release:        1%{?dist}
Summary:        Fast native WhatsApp client

# zapfast itself is MIT; licenses of the statically linked crates are listed
# in THIRD-PARTY-NOTICES.md, LICENSE.dependencies and cargo-vendor.txt.
License:        MIT
URL:            %{forgeurl}
Source0:        %{forgeurl}/archive/%{commit}/zapfast-%{commit}.tar.gz
Source1:        %{name}-vendor-%{shortcommit}.tar.xz

ExclusiveArch:  %{rust_arches}

BuildRequires:  cargo-rpm-macros >= 26
BuildRequires:  rust >= 1.98
BuildRequires:  cmake
BuildRequires:  clang
BuildRequires:  clang-devel
BuildRequires:  gcc-c++
BuildRequires:  perl
BuildRequires:  desktop-file-utils
BuildRequires:  pkgconfig(alsa)
BuildRequires:  pkgconfig(libpipewire-0.3)

# Opened at runtime through dlopen (OpenGL, the window system and the
# keyboard), so rpmbuild cannot see them; both architectures are 64-bit.
Requires:       libGL.so.1()(64bit)
Requires:       libEGL.so.1()(64bit)
Requires:       libxkbcommon.so.0()(64bit)
Requires:       libxkbcommon-x11.so.0()(64bit)
Requires:       libwayland-client.so.0()(64bit)
Requires:       libwayland-cursor.so.0()(64bit)
Requires:       libwayland-egl.so.1()(64bit)
Requires:       libX11.so.6()(64bit)
Requires:       libX11-xcb.so.1()(64bit)
Requires:       libXcursor.so.1()(64bit)
Requires:       libXi.so.6()(64bit)
Requires:       libXrandr.so.2()(64bit)
Requires:       hicolor-icon-theme
Recommends:     google-noto-color-emoji-fonts
Recommends:     xdg-desktop-portal
Provides:       fastsapp = %{version}-%{release}
Obsoletes:      fastsapp < %{version}-%{release}

%description
ZapFast is a native WhatsApp client for the desktop, written in Rust with
egui: no browser engine, about 200 MB of memory when idle. It links as a
companion device of your phone and keeps your chats in an encrypted local
archive.

%prep
%autosetup -n zapfast-%{commit} -p1 -a1
%cargo_prep -v vendor
# ZapFast's .cargo/config.toml sets the build-time [env] the UI reads;
# %%cargo_prep wipes .cargo/, so put it back in the new [env] section.
sed -i '/^\[env\]/a FASTFRAME_EGUI_BIDI = "1"' .cargo/config.toml
# Wire vendored git dependencies (if any) next to crates.io.
awk '/^\[source\./ { keep = ($0 !~ /^\[source\.(crates-io|vendored-sources)\]$/) } keep' \
    vendor/vendor-config.toml >> .cargo/config.toml
# Executable .rs files starting with "#![" break brp-mangle-shebangs.
find vendor -type f -name "*.rs" -perm /111 -exec chmod a-x {} +

%build
%cargo_build
%{cargo_license_summary}
%{cargo_license} > LICENSE.dependencies
%{cargo_vendor_manifest}

%install
install -Dpm0755 target/rpm/zapfast %{buildroot}%{_bindir}/zapfast
install -Dpm0644 packaging/applications/zapfast.desktop \
    %{buildroot}%{_datadir}/applications/zapfast.desktop
install -Dpm0644 packaging/icons/zapfast.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/zapfast.svg
install -Dpm0644 contrib/omarchy/zapfast.json.tpl \
    %{buildroot}%{_datadir}/zapfast/omarchy/zapfast.json.tpl
install -Dpm0755 contrib/omarchy/zapfast-theme \
    %{buildroot}%{_datadir}/zapfast/omarchy/zapfast-theme

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/zapfast.desktop

%files
%license LICENSE THIRD-PARTY-NOTICES.md LICENSE.dependencies cargo-vendor.txt
%doc README.md
%{_bindir}/zapfast
%{_datadir}/applications/zapfast.desktop
%{_datadir}/icons/hicolor/scalable/apps/zapfast.svg
%{_datadir}/zapfast/

%changelog
