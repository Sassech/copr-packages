# Built via .copr/Makefile (scripts/make-srpm.sh): it resolves the latest
# upstream release tag and prepends %%global commit/upstream_version, and
# provides Source0 plus the vendored crates in Source1 (offline build).
%global forgeurl https://github.com/chmln/sd
%global srpm_track release
%global cargo_manifest_dir .
%{!?commit:%global commit 0000000000000000000000000000000000000000}
%{!?upstream_version:%global upstream_version 0}
%global shortcommit %(c=%{commit}; echo ${c:0:7})

Name:           sd
Version:        %{upstream_version}
Release:        1%{?dist}
Summary:        Intuitive find and replace command-line tool

# sd itself is MIT; licenses of the statically linked crates are listed in
# LICENSE.dependencies and cargo-vendor.txt.
License:        MIT
URL:            %{forgeurl}
Source0:        %{forgeurl}/archive/%{commit}/sd-%{commit}.tar.gz
Source1:        %{name}-vendor-%{shortcommit}.tar.xz

ExclusiveArch:  %{rust_arches}

BuildRequires:  cargo-rpm-macros >= 26

%description
sd is a find and replace tool. It uses the regular expression syntax of
JavaScript and Python, takes plain strings with a flag, and edits files in
place by default.

%prep
%autosetup -n sd-%{commit} -p1 -a1
%cargo_prep -v vendor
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
install -Dpm0755 target/rpm/sd %{buildroot}%{_bindir}/sd
# Man page and completions are generated upstream (xtask) and shipped in gen/.
install -Dpm0644 gen/sd.1 %{buildroot}%{_mandir}/man1/sd.1
install -Dpm0644 gen/completions/sd.bash %{buildroot}%{bash_completions_dir}/sd
install -Dpm0644 gen/completions/sd.fish %{buildroot}%{fish_completions_dir}/sd.fish
install -Dpm0644 gen/completions/_sd %{buildroot}%{zsh_completions_dir}/_sd

%check
test "$(echo 'hello world' | %{buildroot}%{_bindir}/sd world rpm)" = "hello rpm"

%files
%license LICENSE LICENSE.dependencies cargo-vendor.txt
%doc README.md CHANGELOG.md
%{_bindir}/sd
%{_mandir}/man1/sd.1*
%{bash_completions_dir}/sd
%{fish_completions_dir}/sd.fish
%{zsh_completions_dir}/_sd

%changelog
