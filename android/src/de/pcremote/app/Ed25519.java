package de.pcremote.app;

import java.math.BigInteger;
import java.security.MessageDigest;

/**
 * Ed25519-Signaturpruefung (RFC 8032), nur Verifizieren. Reine Java-Rechnung, damit es auch auf aelteren
 * Android-Versionen laeuft. Prueft, dass ein Update wirklich vom Entwickler stammt.
 */
final class Ed25519 {
    private static final BigInteger P = BigInteger.ONE.shiftLeft(255).subtract(BigInteger.valueOf(19));
    private static final BigInteger L = BigInteger.ONE.shiftLeft(252).add(new BigInteger("27742317777372353535851937790883648493"));
    private static final BigInteger D = BigInteger.valueOf(-121665).multiply(BigInteger.valueOf(121666).modInverse(P)).mod(P);
    private static final BigInteger I = BigInteger.valueOf(2).modPow(P.subtract(BigInteger.ONE).shiftRight(2), P);
    private static final BigInteger[] B;

    static {
        BigInteger y = BigInteger.valueOf(4).multiply(BigInteger.valueOf(5).modInverse(P)).mod(P);
        B = new BigInteger[]{recoverX(y, 0), y};
    }

    private Ed25519() {}

    private static BigInteger recoverX(BigInteger y, int sign) {
        BigInteger y2 = y.multiply(y).mod(P);
        BigInteger x2 = y2.subtract(BigInteger.ONE).multiply(D.multiply(y2).add(BigInteger.ONE).modInverse(P)).mod(P);
        if (x2.signum() == 0) return sign == 0 ? BigInteger.ZERO : null;
        BigInteger x = x2.modPow(P.add(BigInteger.valueOf(3)).shiftRight(3), P);
        if (x.multiply(x).subtract(x2).mod(P).signum() != 0) x = x.multiply(I).mod(P);
        if (x.multiply(x).subtract(x2).mod(P).signum() != 0) return null;
        if ((x.testBit(0) ? 1 : 0) != sign) x = P.subtract(x);
        return x;
    }

    private static BigInteger[] add(BigInteger[] a, BigInteger[] b) {
        BigInteger t = D.multiply(a[0]).multiply(b[0]).multiply(a[1]).multiply(b[1]).mod(P);
        BigInteger x = a[0].multiply(b[1]).add(b[0].multiply(a[1])).multiply(BigInteger.ONE.add(t).modInverse(P)).mod(P);
        BigInteger y = a[1].multiply(b[1]).add(a[0].multiply(b[0])).multiply(BigInteger.ONE.subtract(t).mod(P).modInverse(P)).mod(P);
        return new BigInteger[]{x, y};
    }

    private static BigInteger[] mul(BigInteger[] p, BigInteger e) {
        BigInteger[] r = {BigInteger.ZERO, BigInteger.ONE};
        for (int i = e.bitLength() - 1; i >= 0; i--) {
            r = add(r, r);
            if (e.testBit(i)) r = add(r, p);
        }
        return r;
    }

    private static BigInteger le(byte[] b, int off, int len) {
        byte[] r = new byte[len + 1];
        for (int i = 0; i < len; i++) r[len - i] = b[off + i];
        return new BigInteger(r);
    }

    private static BigInteger[] decode(byte[] b, int off) {
        byte[] y = new byte[32];
        System.arraycopy(b, off, y, 0, 32);
        int sign = (y[31] >> 7) & 1;
        y[31] &= 0x7f;
        BigInteger yy = le(y, 0, 32);
        if (yy.compareTo(P) >= 0) return null;
        BigInteger x = recoverX(yy, sign);
        return x == null ? null : new BigInteger[]{x, yy};
    }

    /** @return true nur, wenn sig (64 Byte) eine gueltige Signatur von msg mit dem oeffentlichen Schluessel pub (32 Byte) ist. */
    static boolean verify(byte[] pub, byte[] msg, byte[] sig) {
        try {
            if (pub == null || sig == null || pub.length != 32 || sig.length != 64) return false;
            BigInteger[] a = decode(pub, 0), r = decode(sig, 0);
            if (a == null || r == null) return false;
            BigInteger s = le(sig, 32, 32);
            if (s.compareTo(L) >= 0) return false;
            MessageDigest md = MessageDigest.getInstance("SHA-512");
            md.update(sig, 0, 32);
            md.update(pub);
            md.update(msg);
            BigInteger h = le(md.digest(), 0, 64).mod(L);
            BigInteger[] left = mul(B, s), right = add(r, mul(a, h));
            return left[0].equals(right[0]) && left[1].equals(right[1]);
        } catch (Exception e) {
            return false;
        }
    }
}
