TARGET = informe_correccion_fp

all: $(TARGET).pdf

$(TARGET).pdf: $(TARGET).tex
	pdflatex -interaction=nonstopmode $(TARGET).tex
	pdflatex -interaction=nonstopmode $(TARGET).tex

clean:
	rm -f $(TARGET).aux $(TARGET).log $(TARGET).out $(TARGET).toc $(TARGET).fls $(TARGET).fdb_latexmk $(TARGET).synctex.gz
