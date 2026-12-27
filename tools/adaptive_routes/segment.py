"""Independently witnessed segments of two or three structural actions."""
from dataclasses import dataclass
from learned_routes.vocabulary import Nav, includes, valid_mask


@dataclass(frozen=True)
class Segment:
    shapes: tuple[int, ...]
    actions: tuple[Nav, ...]
    markers: tuple[Nav, ...]

    def __post_init__(self):
        if any(type(v) is not tuple for v in (self.shapes,self.actions,self.markers)):
            raise ValueError('invalid structural tuple')
        n=len(self.shapes)
        if (n not in (2,3) or len(self.actions)!=n or len(self.markers)!=n-1
                or not all(valid_mask(s) for s in self.shapes) or len(set(self.shapes))!=n
                or not all(type(a) is Nav for a in (*self.actions,*self.markers))
                or len(set(self.actions))!=n or set(self.actions)&set(self.markers)):
            raise ValueError('invalid structural segment')
        if not all(includes(s,a) for s,a in zip(self.shapes,self.actions)):
            raise ValueError('action is absent from witnessed menu')
        previous=0
        for i,(shape,action) in enumerate(zip(self.shapes,self.actions)):
            if includes(previous,action):raise ValueError('continuation was already visible')
            previous|=shape
            if i and not (includes(shape,self.markers[i-1]) and includes(self.shapes[i-1],self.markers[i-1])):
                raise ValueError('marker not witnessed on both adjacent menus')

    @property
    def length(self):return len(self.actions)

    @property
    def source(self):return self.shapes[0]

    def values(self):
        a,b=self.shapes[:2];x,y=self.actions[:2];m=self.markers[0]
        if self.length==2:return a,int(x),b,int(y),0,0,int(m),0
        return a,int(x),b,int(y),self.shapes[2],int(self.actions[2]),int(m),int(self.markers[1])

    @classmethod
    def decode(cls,values):
        if len(values)!=8 or any(type(v) is not int for v in values):raise ValueError('invalid segment encoding')
        a,x,b,y,c,z,m,n=values
        if (c,z,n)==(0,0,0):return cls((a,b),(Nav(x),Nav(y)),(Nav(m),))
        if not all((c,z,n)):raise ValueError('partial sentinel')
        return cls((a,b,c),(Nav(x),Nav(y),Nav(z)),(Nav(m),Nav(n)))

    def prefix_of(self,other):
        """The shorter choice can be represented as a prefix of a longer offer."""
        n=self.length
        return (n<other.length and self.shapes==other.shapes[:n]
                and self.actions==other.actions[:n] and self.markers==other.markers[:n-1])
