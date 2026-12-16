"""Write translated MSI tables through the Unicode Windows Installer APIs."""
import ctypes as c
from msilib import Binary, schema

_dll=c.WinDLL("msi")
_columns={t.name:[f[1] for f in t.fields] for t in schema.tables}


def checked(status, operation):
    if status: raise OSError(status,operation)


class Database:
    def __init__(self,path):
        self.handle=c.c_uint()
        checked(_dll.MsiOpenDatabaseW(str(path),c.c_void_p(1),c.byref(self.handle)),"Open MSI")

    def execute(self,sql,parameters=()):
        view=c.c_uint()
        checked(_dll.MsiDatabaseOpenViewW(self.handle,sql,c.byref(view)),sql)
        record=_dll.MsiCreateRecord(len(parameters))
        try:
            for i,value in enumerate(parameters,1):
                if value is None: continue
                if isinstance(value,int): rc=_dll.MsiRecordSetInteger(record,i,value)
                elif isinstance(value,Binary): rc=_dll.MsiRecordSetStreamW(record,i,value.name)
                else: rc=_dll.MsiRecordSetStringW(record,i,value)
                checked(rc,"Bind "+sql)
            checked(_dll.MsiViewExecute(view,record),sql)
        finally:
            _dll.MsiCloseHandle(record); _dll.MsiViewClose(view); _dll.MsiCloseHandle(view)

    def add(self,table,rows):
        fields=_columns[table]
        columns=",".join(chr(96)+f+chr(96) for f in fields)
        query="INSERT INTO {q}{t}{q} ({cols}) VALUES ({args})".format(q=chr(96),t=table,cols=columns,args=",".join("?" for _ in fields))
        for row in rows:
            if len(row)!=len(fields): raise ValueError((table,row))
            self.execute(query,row)

    def commit(self): checked(_dll.MsiDatabaseCommit(self.handle),"Commit MSI")
    def close(self): _dll.MsiCloseHandle(self.handle)


class Button:
    def __init__(self,page,name): self.page,self.name=page,name
    def event(self,event,argument,condition="1",order=1):
        self.page.db.add("ControlEvent",[(self.page.name,self.name,event,argument,condition,order)])


class Page:
    def __init__(self,db,name,x,y,w,h,flags,title,first,default,cancel):
        self.db,self.name=db,name
        db.add("Dialog",[(name,x,y,w,h,flags,title,first,default,cancel)])
    def control(self,key,kind,x,y,w,h,flags,prop,text,nxt,helptext):
        self.db.add("Control",[(self.name,key,kind,x,y,w,h,flags,prop,text,nxt,helptext)])
    def text(self,key,x,y,w,h,flags,text): self.control(key,"Text",x,y,w,h,flags,None,text,None,None)
    def line(self,key,x,y,w,h): self.control(key,"Line",x,y,w,h,1,None,None,None,None)
    def pushbutton(self,key,x,y,w,h,flags,text,nxt):
        self.control(key,"PushButton",x,y,w,h,flags,None,text,nxt,None); return Button(self,key)
