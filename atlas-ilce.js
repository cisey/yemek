/* Shared identity only; guide filenames come from generated source metadata. */
globalThis.AtlasIlce=Object.freeze({normalize(value){
 return String(value??'').toLocaleLowerCase('tr').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ı/g,'i').replace(/[^a-z0-9]/g,'');
}});
