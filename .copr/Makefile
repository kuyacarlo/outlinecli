NAME = outline-cli
VERSION = $(shell awk '/^Version:/ {print $$2}' ../$(NAME).spec)
outdir ?= $(CURDIR)

.PHONY: srpm

srpm:
	git -C .. archive --format=tar --prefix="$(NAME)-$(VERSION)/" HEAD | gzip -n > ../$(NAME)-$(VERSION).tar.gz
	rpmbuild -bs ../$(NAME).spec \
		--define "_sourcedir $(CURDIR)/.." \
		--define "_srcrpmdir $(outdir)"
