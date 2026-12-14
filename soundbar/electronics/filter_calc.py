"""Prüft den Schutz-Hochpass (Sallen-Key, 2. Ordnung, ca. 80 Hz) per Knotenanalyse und zeichnet den Frequenzgang."""
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, os
f=np.logspace(1,4.3,600); s=2j*np.pi*f
C=100e-9; R1=15e3; R2=27e3         # Schutz-Hochpass 80 Hz: C1=C2=100n, R1=15k, R2=27k
def hp(s):
    out=[]
    for si in s:
        A=np.array([[2*si*C+1/R1, -si*C-1/R1],[-si*C, si*C+1/R2]],dtype=complex)
        out.append(np.linalg.solve(A,[si*C,0])[1])
    return np.array(out)
H=hp(s); db=lambda x:20*np.log10(abs(x))
g=lambda fr:np.argmin(abs(f-fr))
print(f"Hochpass: -3 dB bei {f[np.argmin(abs(db(H)+3.01))]:.0f} Hz, bei 40 Hz {db(H[g(40)]):.1f} dB, bei 200 Hz {db(H[g(200)]):.2f} dB")
fig,ax=plt.subplots(figsize=(8,4.2))
ax.semilogx(f,db(H),label='Schutz-Hochpass (Front, Seite, oben) – Bass-Treiber laufen ungefiltert',lw=2)
ax.set_ylim(-30,6); ax.grid(True,which='both',alpha=.3); ax.set_xlabel('Hz'); ax.set_ylabel('dB'); ax.legend(fontsize=8); ax.set_title('Schutz-Hochpass ca. 80 Hz, 12 dB/Okt. (berechnet)')
fig.tight_layout(); fig.savefig(os.path.join(os.path.dirname(__file__),'..','sketches','07_schutzfilter.png'),dpi=130)
