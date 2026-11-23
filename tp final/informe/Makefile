TEX = pdflatex
FLAGS = -interaction=nonstopmode -halt-on-error
TARGET = main.pdf
SRC = main.tex
CHAPTERS = $(wildcard chapters/*.tex)

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(SRC) $(CHAPTERS) plantilla.cls
	$(TEX) $(FLAGS) $(SRC)
	$(TEX) $(FLAGS) $(SRC)

clean:
	rm -f *.aux *.log *.out *.toc *.fls *.fdb_latexmk *.synctex.gz chapters/*.aux
