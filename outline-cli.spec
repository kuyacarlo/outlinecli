Name:           outline-cli
Version:        1.1.0
Release:        1%{?dist}
Summary:        Terminal client for Outline knowledge bases
License:        MIT
URL:            https://github.com/kuyacarlo/outlinecli
Source0:        %{name}-%{version}.tar.gz

BuildRequires:  python3-devel
BuildRequires:  python3-setuptools
BuildRequires:  python3dist(click)
BuildRequires:  python3dist(markdown)
BuildRequires:  python3dist(mcp)
BuildRequires:  python3dist(python-dotenv)
BuildRequires:  python3dist(requests)
BuildRequires:  python3dist(rich)

%description
Outline CLI is a terminal client for managing documents and collections on an
Outline knowledge base.

%prep
%autosetup -n %{name}-%{version}

%build
%py3_build

%install
%py3_install

%check
%{python3} -m unittest discover -s . -t . -p 'test_*.py' -v

%files
%license LICENSE
%{_bindir}/outline
%{python3_sitelib}/outline_cli/
%{python3_sitelib}/outline_cli-*.egg-info/

%changelog
* Sat Dec 26 2026 Nils Begou <nils@begou.dev> - 1.1.0-1
- Initial package
