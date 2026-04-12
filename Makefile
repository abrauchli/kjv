OBJS = src/kjv_main.o \
       src/kjv_match.o \
       src/kjv_ref.o \
       src/kjv_render.o \
       src/intset.o \
       src/strutil.o \
       data/kjv_data.o
WEB_OBJS = src/kjv_main.o \
       src/kjv_match.o \
       src/kjv_ref.o \
       src/kjv_render.o \
       src/intset.o \
       src/strutil.o \
       data/web_data.o
ASV_OBJS = src/kjv_main.o \
       src/kjv_match.o \
       src/kjv_ref.o \
       src/kjv_render.o \
       src/intset.o \
       src/strutil.o \
       data/asv_data.o
CFLAGS += -Wall -Isrc/
LDLIBS += -lreadline

prefix = /usr/local
exec_prefix = $(prefix)
bindir = $(exec_prefix)/bin

.PHONY: all clean install uninstall

all: kjv web asv

kjv: $(OBJS)
	$(CC) -o $@ $(LDFLAGS) $(OBJS) $(LDLIBS)

web: $(WEB_OBJS)
	$(CC) -o $@ $(LDFLAGS) $(WEB_OBJS) $(LDLIBS)

asv: $(ASV_OBJS)
	$(CC) -o $@ $(LDFLAGS) $(ASV_OBJS) $(LDLIBS)

src/kjv_main.o: src/kjv_main.c src/kjv_config.h src/kjv_data.h src/kjv_match.h src/kjv_ref.h src/kjv_render.h src/strutil.h

src/kjv_match.o: src/kjv_match.h src/kjv_match.c src/kjv_config.h src/kjv_data.h src/kjv_ref.h

src/kjv_ref.o: src/kjv_ref.h src/kjv_ref.c src/intset.h src/kjv_data.h

src/kjv_render.o: src/kjv_render.h src/kjv_render.c src/kjv_config.h src/kjv_data.h src/kjv_match.h src/kjv_ref.h

src/insetset.o: src/intset.h src/insetset.c

src/strutil.o: src/strutil.h src/strutil.c

data/kjv_data.o: src/kjv_data.h data/kjv_data.c

data/kjv_data.c: data/kjv.tsv data/generate.awk src/kjv_data.h
	awk -f data/generate.awk $< > $@

data/web_data.o: src/kjv_data.h data/web_data.c

data/web_data.c: data/web.tsv data/generate.awk src/kjv_data.h
	awk -f data/generate.awk $< > $@

data/asv_data.o: src/kjv_data.h data/asv_data.c

data/asv_data.c: data/asv.tsv data/generate.awk src/kjv_data.h
	awk -f data/generate.awk $< > $@

clean:
	rm -rf $(OBJS) $(WEB_OBJS) $(ASV_OBJS) kjv web asv data/kjv_data.c data/web_data.c data/asv_data.c

install:
	install kjv $(bindir)/kjv

uninstall:
	rm -rf $(bindir)/kjv
