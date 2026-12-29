// Dane fikcyjne: zakład nie istnieje, liczby dobrano do sprawdzenia reguł.
import { nowyOperat, nowyWiersz } from '../js/model.js';

export function przyklad() {
  const op = nowyOperat();
  Object.assign(op.met, { zaklad: 'Przykładowy Recykling', adres: 'ul. Testowa 1, 00-000 Przykładowo', dzialki: 'dz. 1/1, obręb Testowy', powiat: 'Komendant Powiatowy PSP w Przykładowie', numer: 'TEST/1', data: 'grudzień 2026 r.', zezwolenie: 'zbieranie', wt: '2026', wl_nazwa: 'Przykładowy Recykling sp. z o.o.', wl_adres: 'ul. Testowa 1', autor: 'Jan Przykładowy', upr: 'upr. nr 0/0000', laczna: '70', roczna: '700', wymiary: '80', wydajnosc: '10', zapas: '200' });
  const s1 = nowyWiersz('strefy', { ozn: 'SP1', nazwa: 'plac', pow: '1200', ochrona: 'brak', tworzywa: 'tak', droga2: 'nie', granica: '5', sciana: 'nie', las: '100', droga: 'tak' });
  const s2 = nowyWiersz('strefy', { ozn: 'SP2', nazwa: 'hala', pow: '400', ochrona: 'brak', ssp: 'nie', oddym: 'nie' });
  op.strefy.push(s1, s2);
  op.miejsca.push(
    nowyWiersz('miejsca', { ozn: 'M1', nazwa: 'plac magazynowy', polozenie: 'poza', pow: '800', sposob: 'stosy', wys: '3', objetosc: '300', sekcja: '400', rozpietosc: '10', dwaboki: 'nie', drogazal: 'nie', oddzielenie: 'pas', pas: '5', kontenery: 'nie', stabilne: 'nie', punkt: 'tak', strefa: s1.id }),
    nowyWiersz('miejsca', { ozn: 'M2', nazwa: 'boks w hali', polozenie: 'budynek', pow: '100', sposob: 'big_bag', wys: '2', objetosc: '50', przekrycie: '1,5', kondygnacja: '1', strefa: s2.id }));
  op.odpady.push(
    nowyWiersz('odpady', { kod: '15 01 02', nazwa: 'Opakowania z tworzyw sztucznych', postac: 'stałe', palny: 'P', chw: '40', rok: '400', miejsce: 'M1', sposob: 'bele', material: 'tworzywa', hc: '43', samo: 'nie' }),
    nowyWiersz('odpady', { kod: '15 01 01', nazwa: 'Opakowania z papieru i tektury', postac: 'stałe', palny: 'P', chw: '20', rok: '200', miejsce: 'm 1', sposob: 'bele', material: 'papier', hc: '16', samo: 'nie' }),
    nowyWiersz('odpady', { kod: '17 04 11', nazwa: 'Kable', postac: 'stałe', palny: 'C', udzial: '0,3', chw: '5', rok: '50', miejsce: 'M2', sposob: 'big-bag', material: 'izolacja', hc: '20', samo: 'nie' }),
    nowyWiersz('odpady', { kod: '17 04 05', nazwa: 'Żelazo i stal', postac: 'stałe', palny: 'N', chw: '5', rok: '50', miejsce: 'M2', sposob: 'pojemnik', samo: 'nie' }));
  op.sasiedzi.push(nowyWiersz('sasiedzi', { strefa: s1.id, obiekt: 'budynek biurowy', typ: 'ZL', odl: '12' }));
  op.budynki.push(nowyWiersz('budynki', { nazwa: 'Hala', pow: '400', grupa: '1', q: '400', klasa: 'E', opis: 'stalowa' }));
  return op;
}
