# vCard Contact Audit

Check local `.vcf` / `.vcard` text for balanced card blocks, supported vCard 3.0/4.0 versions, non-empty formatted names (`FN`), malformed property lines, and duplicate UIDs across cards. Folded lines are unfolded before checks. The contact file is read locally and never modified or uploaded.

```powershell
python vcard_contact_audit.py contacts.vcf
```

Requires Python 3.10+ and the standard library only. Exit status is 0 when the audit passes, 1 when issues are found, and 2 when the input cannot be read.

Run tests with `python -m unittest discover -s tests -v`.
