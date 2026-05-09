COMMON_OBJS = src/kjv_main.o \
              src/kjv_match.o \
              src/kjv_ref.o \
              src/kjv_render.o \
              src/intset.o \
              src/strutil.o

CFLAGS += -Wall -Isrc/
LDLIBS += -lreadline

prefix = /usr/local
exec_prefix = $(prefix)
bindir = $(exec_prefix)/bin

# Each binary corresponds to a translation. Add a new translation by:
#   1. dropping <code>.tsv into data/
#   2. appending <code> to TRANSLATIONS below
TRANSLATIONS = kjv web asv \
               rv1909 rv1865 \
               luther elb1905 menge \
               lsg darby crampon \
               blivre blivretr \
               diodati riveduta

GENERATED_C = $(addprefix data/,$(addsuffix _data.c,$(TRANSLATIONS)))
GENERATED_O = $(addprefix data/,$(addsuffix _data.o,$(TRANSLATIONS)))

.PHONY: all clean install uninstall
.SECONDARY: $(GENERATED_C)

all: $(TRANSLATIONS)

# Per-translation binary: link the shared engine objects with the translation's
# generated data object. Pattern rule expands $* to the translation code.
$(TRANSLATIONS): %: $(COMMON_OBJS) data/%_data.o
	$(CC) -o $@ $(LDFLAGS) $(COMMON_OBJS) data/$*_data.o $(LDLIBS)

src/kjv_main.o: src/kjv_main.c src/kjv_config.h src/kjv_data.h src/kjv_match.h src/kjv_ref.h src/kjv_render.h src/strutil.h
src/kjv_match.o: src/kjv_match.h src/kjv_match.c src/kjv_config.h src/kjv_data.h src/kjv_ref.h
src/kjv_ref.o: src/kjv_ref.h src/kjv_ref.c src/intset.h src/kjv_data.h
src/kjv_render.o: src/kjv_render.h src/kjv_render.c src/kjv_config.h src/kjv_data.h src/kjv_match.h src/kjv_ref.h
src/intset.o: src/intset.h src/intset.c
src/strutil.o: src/strutil.h src/strutil.c

data/%_data.o: data/%_data.c src/kjv_data.h

data/%_data.c: data/%.tsv data/generate.awk src/kjv_data.h
	awk -f data/generate.awk $< > $@

clean:
	rm -rf $(COMMON_OBJS) $(GENERATED_O) $(GENERATED_C) $(TRANSLATIONS)

install:
	install kjv $(bindir)/kjv

uninstall:
	rm -rf $(bindir)/kjv
