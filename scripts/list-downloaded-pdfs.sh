#!/bin/sh
# Lists the PDFs you downloaded this year on a Mac, with the date and the web address each came
# from, so Research Wrapped on another computer can count them. Nothing is uploaded: it writes
# one file, pdfs-from-<this Mac's name>.csv, on your Desktop. Run it in Terminal:
#
#   sh list-downloaded-pdfs.sh
#
# It looks in Downloads, Desktop and Documents only, not shared folders (Dropbox can carry the
# web address of a PDF someone else downloaded). The list includes PDFs that aren't papers, such
# as receipts; Research Wrapped keeps only the ones that lead to a paper.

year=${YEAR:-$(date +%Y)}
out=${OUT:-"$HOME/Desktop/pdfs-from-$(scutil --get ComputerName 2>/dev/null | tr -c 'A-Za-z0-9\n' '-' || echo mac).csv"}
echo "downloaded,url,referrer,title" > "$out"
mdfind -onlyin "$HOME/Downloads" -onlyin "$HOME/Desktop" -onlyin "$HOME/Documents" \
	"kMDItemContentType == \"com.adobe.pdf\" && kMDItemFSCreationDate >= \$time.iso($year-01-01) && kMDItemWhereFroms == \"*\"" |
	while IFS= read -r f; do
		d=$(mdls -raw -name kMDItemFSCreationDate "$f" | sed -E 's/^([0-9-]+) ([0-9:]+) \+0000$/\1T\2+00:00/')
		u=$(mdls -raw -name kMDItemWhereFroms "$f" | grep -o '"[^"]*"' | tr -d '"')
		printf '"%s","%s","%s","%s"\n' "$d" "$(echo "$u" | sed -n 1p)" "$(echo "$u" | sed -n 2p)" \
			"$(basename "$f" .pdf | tr '"' "'")" >>"$out"
	done
echo "Saved $(($(wc -l <"$out") - 1)) PDFs to $out"
