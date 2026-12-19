# Built via .copr/Makefile (scripts/make-srpm.sh): it resolves the latest
# upstream release tag and prepends %%global commit/upstream_version, and
# provides Source0 plus the vendored crates in Source1 (offline build).
%global forgeurl https://github.com/orhun/git-cliff
%global srpm_track release
%global cargo_manifest_dir .
%{!?commit:%global commit 0000000000000000000000000000000000000000}
%{!?upstream_version:%global upstream_version 0}
%global shortcommit %(c=%{commit}; echo ${c:0:7})

Name:           git-cliff
Version:        %{upstream_version}
Release:        1%{?dist}
Summary:        Highly customizable changelog generator for conventional commits

# git-cliff itself is MIT OR Apache-2.0; licenses of the statically linked
# crates are listed in LICENSE.dependencies and cargo-vendor.txt.
License:        MIT OR Apache-2.0
URL:            %{forgeurl}
Source0:        %{forgeurl}/archive/%{commit}/git-cliff-%{commit}.tar.gz
Source1:        %{name}-vendor-%{shortcommit}.tar.xz

ExclusiveArch:  %{rust_arches}

BuildRequires:  cargo-rpm-macros >= 26

%description
git-cliff generates changelog files from the Git history by using
conventional commits and regex-powered custom parsers. Its Tera-based
templates and TOML configuration control the output, and the remote
integrations link commits to GitHub, GitLab, Gitea, Bitbucket and Azure DevOps
pull requests and authors.

%prep
%autosetup -n git-cliff-%{commit} -p1 -a1
%cargo_prep -v vendor
# Wire vendored git dependencies (if any) next to crates.io.
awk '/^\[source\./ { keep = ($0 !~ /^\[source\.(crates-io|vendored-sources)\]$/) } keep' \
    vendor/vendor-config.toml >> .cargo/config.toml
# Executable .rs files starting with "#![" break brp-mangle-shebangs.
find vendor -type f -name "*.rs" -perm /111 -exec chmod a-x {} +
# The distro package is updated by dnf: drop the update checker (it calls
# the GitHub API at runtime) but keep every remote integration.
sed -i 's/^default = \["update-informer", "integrations"\]/default = ["integrations"]/' git-cliff/Cargo.toml
grep -q '^default = \["integrations"\]' git-cliff/Cargo.toml

%build
%cargo_build
%{cargo_license_summary}
%{cargo_license} > LICENSE.dependencies
%{cargo_vendor_manifest}
mkdir -p gen
OUT_DIR=gen target/rpm/git-cliff-mangen
OUT_DIR=gen target/rpm/git-cliff-completions

%install
install -Dpm0755 target/rpm/git-cliff %{buildroot}%{_bindir}/git-cliff
install -Dpm0644 gen/git-cliff.1 %{buildroot}%{_mandir}/man1/git-cliff.1
install -Dpm0644 gen/git-cliff.bash %{buildroot}%{bash_completions_dir}/git-cliff
install -Dpm0644 gen/git-cliff.fish %{buildroot}%{fish_completions_dir}/git-cliff.fish
install -Dpm0644 gen/_git-cliff %{buildroot}%{zsh_completions_dir}/_git-cliff

%check
%{buildroot}%{_bindir}/git-cliff --version

%files
%license LICENSE-MIT LICENSE-APACHE LICENSE.dependencies cargo-vendor.txt
%doc README.md CHANGELOG.md
%{_bindir}/git-cliff
%{_mandir}/man1/git-cliff.1*
%{bash_completions_dir}/git-cliff
%{fish_completions_dir}/git-cliff.fish
%{zsh_completions_dir}/_git-cliff

%changelog
