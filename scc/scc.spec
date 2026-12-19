# Built via .copr/Makefile (scripts/make-srpm.sh): it resolves the latest
# upstream release tag and prepends %%global commit/upstream_version.
# Go modules are vendored upstream (vendor/), so the build is offline and no
# Source1 is needed (no cargo_manifest_dir).
%global forgeurl https://github.com/boyter/scc
%global srpm_track release
# Build in module mode so -mod=vendor uses upstream's vendor/ (offline).
%global gomodulesmode GO111MODULE=on
%{!?commit:%global commit 0000000000000000000000000000000000000000}
%{!?upstream_version:%global upstream_version 0}

Name:           scc
Version:        %{upstream_version}
Release:        1%{?dist}
Summary:        Fast code counter with complexity calculations and COCOMO estimates

# scc itself is MIT; vendored Go modules are listed in vendor/modules.txt.
License:        MIT
URL:            %{forgeurl}
Source0:        %{forgeurl}/archive/%{commit}/scc-%{commit}.tar.gz

ExclusiveArch:  %{golang_arches}

BuildRequires:  golang >= 1.26
BuildRequires:  go-rpm-macros

%description
scc (Sloc, Cloc and Code) counts lines of code, blank lines, comment lines
and physical lines of source code in many programming languages. It also
estimates code complexity and COCOMO cost, and reports in several formats
(tabular, JSON, CSV, HTML, OpenMetrics).

%prep
%autosetup -n scc-%{commit} -p1

%build
export GOFLAGS="-mod=vendor"
%gobuild -o _build/bin/scc .

%install
install -Dpm0755 _build/bin/scc %{buildroot}%{_bindir}/scc

%check
%{buildroot}%{_bindir}/scc --version
%{buildroot}%{_bindir}/scc --no-cocomo processor >/dev/null

%files
%license LICENSE
%doc README.md LANGUAGES.md vendor/modules.txt
%{_bindir}/scc

%changelog
