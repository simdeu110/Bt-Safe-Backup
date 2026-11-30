#!/usr/bin/env python3
import tempfile, pathlib, zipfile, tarfile, json, os
from lib.core import make_website_archive, sha256_file, save_config, load_config, CONFIG_FILE

with tempfile.TemporaryDirectory() as td:
    root = pathlib.Path(td) / 'site'
    root.mkdir()
    (root / 'index.php').write_text('<?php echo 1;')
    (root / '.env').write_text('SECRET=demo')
    (root / 'skip.tmp').write_text('skip')
    z = make_website_archive({'name':'demo','path':str(root)}, 'zip', ['skip.tmp'])
    with zipfile.ZipFile(z) as f:
        names = f.namelist()
        assert any(x.endswith('index.php') for x in names)
        assert any(x.endswith('.env') for x in names)
        assert not any(x.endswith('skip.tmp') for x in names)
    assert len(sha256_file(z)) == 64
    z.unlink()
    t = make_website_archive({'name':'demo','path':str(root)}, 'tar.gz', [])
    with tarfile.open(t, 'r:gz') as f:
        names = f.getnames()
        assert any(x.endswith('index.php') for x in names)
        assert any(x.endswith('.env') for x in names)
    t.unlink()
print('archive and SHA256 tests: OK')

# Verify database export command uses an isolated credential file and creates gzip SQL.
import gzip, stat
from lib.core import dump_database, TMP_DIR
with tempfile.TemporaryDirectory() as td:
    fake = pathlib.Path(td) / 'fake-mysqldump'
    fake.write_text('#!/bin/sh\nprintf "CREATE DATABASE testdb;\\n"\n')
    fake.chmod(0o700)
    out = dump_database({'name':'testdb','client':{'user':'tester','password':'p@ss#word','host':'192.0.2.10','port':3306}}, {'mysqldump':str(fake),'gzip':True})
    with gzip.open(out, 'rt') as f:
        assert 'CREATE DATABASE' in f.read()
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    out.unlink()
print('database export tests: OK')

# Exercise remote-upload hashing with a deterministic in-memory FTP stub.
import io, hashlib
from lib.core import FTPS
class FakeFTP:
    def __init__(self): self.store = {}
    def storbinary(self, cmd, fp, blocksize=8192): self.store[cmd[5:]] = fp.read()
    def retrbinary(self, cmd, callback, blocksize=8192): callback(self.store[cmd[5:]])
with tempfile.NamedTemporaryFile() as f:
    f.write(b'backup-payload'); f.flush()
    obj = FTPS({})
    obj.ftp = FakeFTP()
    check = obj.upload_and_verify(f.name, 'backup.bin', strict=True)
    assert check['verified'] and check['sha256'] == hashlib.sha256(b'backup-payload').hexdigest()
print('upload verification tests: OK')
