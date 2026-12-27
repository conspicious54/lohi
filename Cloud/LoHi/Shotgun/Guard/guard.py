"""Read-only, receipt-bound comparison of three protected HALL streams."""
import contextlib, hashlib, json, math, os, re, stat, struct, sys

class Invalid(Exception): pass
class Changed(Exception): pass

def require(value):
    if not value:
        raise Invalid

def stamp(f):
    s=os.fstat(f.fileno())
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

@contextlib.contextmanager
def readonly(path):
    require(hasattr(os,'O_NOFOLLOW'))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb',buffering=0) as f:
        require(stat.S_ISREG(os.fstat(fd).st_mode))
        start=stamp(f)
        yield f
        require(stamp(f)==start)
        s=os.stat(path,follow_symlinks=False)
        require((s.st_dev,s.st_ino)==start[:2])

def receipt(f):
    def fields(pairs):
        require(len(pairs)==len(dict(pairs)))
        return dict(pairs)
    require(0<stamp(f)[2]<=16384)
    data=json.loads(f.read(16385),object_pairs_hook=fields)
    require(type(data) is dict and set(data)=={'baseline_sha256','streams'})
    rows=data['streams']
    require(type(rows) is list and len(rows)==3)
    for row in rows:
        require(type(row) is dict and set(row)=={'section','scope','vertices','indices','sha256'})
        require(type(row['section']) is int and 0<=row['section']<64)
        require(row['scope'] in ('whole','slice'))
        for key,stride in [('vertices',35),('indices',12)]:
            span=row[key]
            require(type(span) is list and len(span)==2 and all(type(a) is int for a in span))
            require(span[0]>=0 and span[1]>0 and all(a%stride==0 for a in span))
    require(len({r['section'] for r in rows})==3)
    for digest in [data['baseline_sha256']]+[r['sha256'] for r in rows]:
        require(type(digest) is str and re.fullmatch('[a-f0-9]{64}',digest))
    return data

def read(f,n):
    chunk=f.read(n)
    require(len(chunk)==n)
    return chunk

def layout(f):
    # Mirrors Pipeline/hall.py. Validate all sections before comparing any slice.
    size=stamp(f)[2]
    count,=struct.unpack('<I',read(f,4))
    require(1<=count<=64)
    result=[]
    for _ in range(count):
        n,m=struct.unpack('<II',read(f,8))
        require(n and m and m%3==0 and 35*n+4*m<=size-f.tell())
        result.append(((f.tell(),n*35),(f.tell()+n*35,m*4)))
        for i in range(0,n,8192):
            vertices=read(f,min(8192,n-i)*35)
            for v in struct.iter_unpack('<8f3x',vertices):
                require(all(map(math.isfinite,v)))
        for i in range(0,m,8192):
            idx=read(f,min(8192,m-i)*4)
            require(all(j<n for j, in struct.iter_unpack('<I',idx)))
    require(f.tell()==size)
    return result

def digest(f,spans):
    h=hashlib.sha256()
    for pos,n in spans:
        f.seek(pos)
        while n:
            chunk=read(f,min(n,262144))
            h.update(chunk)
            n-=len(chunk)
    return h.hexdigest()

def spans(f,sections,row):
    require(row['section']<len(sections))
    result=[]
    for (base,total),key in zip(sections[row['section']],('vertices','indices')):
        offset,n=row[key]
        require(offset+n<=total)
        if row['scope']=='whole':
            require(offset==0 and n==total)
        result.append((base+offset,n))
    low=row['vertices'][0]//35
    high=low+row['vertices'][1]//35
    pos,n=result[1]
    f.seek(pos)
    while n:
        buf=read(f,min(n,32768))
        require(all(low<=j<high for j, in struct.iter_unpack('<I',buf)))
        n-=len(buf)
    return result

def compare(original,candidate,evidence):
    with readonly(evidence) as rf, readonly(original) as a, readonly(candidate) as b:
        require(len({stamp(f)[:2] for f in (rf,a,b)})==3)
        info=receipt(rf)
        prev=layout(a)
        require(digest(a,[(0,stamp(a)[2])])==info['baseline_sha256'])
        approved=[]
        for row in info['streams']:
            old=spans(a,prev,row)
            require(digest(a,old)==row['sha256'])
            approved.append((row,old))
        new=layout(b)
        require(len(new)==len(prev))
        for row,old in approved:
            fresh=spans(b,new,row)
            for (i,n),(j,_) in zip(old,fresh):
                a.seek(i);b.seek(j)
                while n:
                    size=min(n,262144)
                    if read(a,size)!=read(b,size):
                        raise Changed
                    n-=size

def main(args):
    if len(args)!=3:
        print('Usage: guard.py ORIGINAL CANDIDATE PRIVATE_RECEIPT')
        return 2
    try:
        compare(*args)
    except Changed:
        print('FAIL protected stream bytes changed')
        return 1
    except (Invalid,ValueError,OSError,OverflowError,RecursionError,struct.error):
        print('UNVERIFIED invalid input, changed layout or unconfirmed baseline')
        return 2
    print('PASS three caller-designated HALL streams match the evidence and candidate')
    return 0

if __name__=='__main__':
    sys.exit(main(sys.argv[1:]))
