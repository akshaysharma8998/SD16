"""Symmetric layout of a clocked sense amplifier with static decision storage."""
from active import Path,build,extract_rc

ports="ip im clk q qb vp vn".split()
half=[
    ("n",3,.5,"t1","qb","vn","vn"),
    ("n",3,.5,"q","sp","t1","vn"),
    ("p",3,.5,"q","qb","vp","vp"),
    ("p",3,.5,"q","sp","vp","vp"),
    ("p",5,.5,"sp","clk","vp","vp"),
    ("p",5,.5,"sp","sm","vp","vp"),
    ("n",5,.5,"sp","sm","ap","vn"),
    ("p",5,.5,"ap","clk","vp","vp"),
    ("n",10,.5,"ap","ip","tail","vn")]
swap={"t1":"t2","qb":"q","sp":"sm","ip":"im","ap":"am"}
swap.update({v:k for k,v in swap.items()})
right=[(t,w,l,*(swap.get(n,n) for n in nodes)) for t,w,l,*nodes in reversed(half)]
devices=half+[("n",15,.5,"tail","clk","vn","vn")]+right
name="adc_sense"
build(name,ports,devices,"Xq ip im clk q qb vp vn sense33")
extract_rc(Path("build",name).resolve(),name)
