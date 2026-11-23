:- encoding(utf8).

% Base de conocimiento médica y reglas de triaje y diagnóstico.

% Dinámicos: el lenguaje de reglas los amplía con assertz/retract (consultar otro .pl los reemplazaría).
:- dynamic sintoma_peso/3.
:- dynamic especialista_recomendado/2.
:- dynamic especialidad/1.
:- dynamic prevalencia/2.
:- dynamic nombre_visible/2.

% escala_peso(Min, Max): escala de los pesos de sintoma_peso/3.
escala_peso(1, 5).

% sintoma_peso(Enfermedad, Sintoma, Peso): cuanto más característico el síntoma, más pesa.
sintoma_peso(gripe, fiebre, 3).
sintoma_peso(gripe, tos, 2).
sintoma_peso(gripe, dolor_cabeza, 2).
sintoma_peso(gripe, malestar_general, 1).

sintoma_peso(covid19, fiebre, 2).
sintoma_peso(covid19, tos, 2).
sintoma_peso(covid19, perdida_olfato, 4).
sintoma_peso(covid19, dificultad_respiratoria, 3).

sintoma_peso(neumonia, fiebre, 2).
sintoma_peso(neumonia, tos, 2).
sintoma_peso(neumonia, dificultad_respiratoria, 3).
sintoma_peso(neumonia, dolor_pecho, 3).

sintoma_peso(asma, tos, 2).
sintoma_peso(asma, dificultad_respiratoria, 4).
sintoma_peso(asma, silbido_al_respirar, 3).

sintoma_peso(bronquitis, tos, 4).
sintoma_peso(bronquitis, fiebre, 1).
sintoma_peso(bronquitis, silbido_al_respirar, 2).
sintoma_peso(bronquitis, malestar_general, 1).

sintoma_peso(hipertension_crisis, dolor_cabeza, 3).
sintoma_peso(hipertension_crisis, mareo, 2).
sintoma_peso(hipertension_crisis, presion_alta, 4).

sintoma_peso(diabetes_descompensada, sed_excesiva, 4).
sintoma_peso(diabetes_descompensada, orina_frecuente, 3).
sintoma_peso(diabetes_descompensada, cansancio, 2).
sintoma_peso(diabetes_descompensada, perdida_peso, 2).

sintoma_peso(migrana, dolor_cabeza, 4).
sintoma_peso(migrana, nausea, 2).
sintoma_peso(migrana, sensibilidad_luz, 3).

sintoma_peso(gastroenteritis, diarrea, 4).
sintoma_peso(gastroenteritis, nausea, 2).
sintoma_peso(gastroenteritis, vomito, 3).
sintoma_peso(gastroenteritis, dolor_abdominal, 2).

sintoma_peso(dermatitis, picazon, 4).
sintoma_peso(dermatitis, enrojecimiento_piel, 3).
sintoma_peso(dermatitis, descamacion, 2).

sintoma_peso(infeccion_urinaria, ardor_al_orinar, 4).
sintoma_peso(infeccion_urinaria, orina_frecuente, 2).
sintoma_peso(infeccion_urinaria, orina_turbia, 3).
sintoma_peso(infeccion_urinaria, dolor_abdominal, 1).

sintoma_peso(amigdalitis, dolor_garganta, 4).
sintoma_peso(amigdalitis, dificultad_para_tragar, 3).
sintoma_peso(amigdalitis, ganglios_inflamados, 2).
sintoma_peso(amigdalitis, fiebre, 2).

% Se deriva de sintoma_peso/3 para no duplicar el conocimiento.
enfermedad_sintoma(Enfermedad, Sintoma) :-
    sintoma_peso(Enfermedad, Sintoma, _).

% especialista_recomendado(Enfermedad, Especialidad).
especialista_recomendado(gripe, medicina_general).
especialista_recomendado(covid19, neumologia).
especialista_recomendado(neumonia, neumologia).
especialista_recomendado(asma, neumologia).
especialista_recomendado(bronquitis, neumologia).
especialista_recomendado(hipertension_crisis, cardiologia).
especialista_recomendado(diabetes_descompensada, endocrinologia).
especialista_recomendado(migrana, neurologia).
especialista_recomendado(gastroenteritis, gastroenterologia).
especialista_recomendado(dermatitis, dermatologia).
especialista_recomendado(infeccion_urinaria, urologia).
especialista_recomendado(amigdalitis, otorrinolaringologia).

% prevalencia(Enfermedad, N): 1 rara, 2 común, 3 muy común; desempata diagnósticos.
prevalencia(gripe, 3).
prevalencia(covid19, 2).
prevalencia(neumonia, 2).
prevalencia(asma, 2).
prevalencia(bronquitis, 2).
prevalencia(hipertension_crisis, 2).
prevalencia(diabetes_descompensada, 2).
prevalencia(migrana, 2).
prevalencia(gastroenteritis, 3).
prevalencia(dermatitis, 2).
prevalencia(infeccion_urinaria, 2).
prevalencia(amigdalitis, 3).

% Sin hecho de prevalencia, la enfermedad se considera rara.
prevalencia_de(Enfermedad, N) :-
    prevalencia(Enfermedad, N), !.
prevalencia_de(_, 1).

% Catálogo de especialidades a las que se puede derivar.
especialidad(emergencias).
especialidad(medicina_general).
especialidad(neumologia).
especialidad(cardiologia).
especialidad(endocrinologia).
especialidad(neurologia).
especialidad(gastroenterologia).
especialidad(dermatologia).
especialidad(urologia).
especialidad(otorrinolaringologia).

% Derivación automática que impone el nivel de triaje.
especialidad_por_triaje('Urgencia Roja', emergencias).

% nombre_visible(Atomo, Texto): texto con tildes para la interfaz.
nombre_visible(gripe, 'Gripe').
nombre_visible(covid19, 'Covid-19').
nombre_visible(neumonia, 'Neumonía').
nombre_visible(asma, 'Asma').
nombre_visible(bronquitis, 'Bronquitis').
nombre_visible(hipertension_crisis, 'Crisis hipertensiva').
nombre_visible(diabetes_descompensada, 'Diabetes descompensada').
nombre_visible(migrana, 'Migraña').
nombre_visible(gastroenteritis, 'Gastroenteritis').
nombre_visible(dermatitis, 'Dermatitis').
nombre_visible(infeccion_urinaria, 'Infección urinaria').
nombre_visible(amigdalitis, 'Amigdalitis').

nombre_visible(emergencias, 'Emergencias').
nombre_visible(medicina_general, 'Medicina general').
nombre_visible(neumologia, 'Neumología').
nombre_visible(cardiologia, 'Cardiología').
nombre_visible(endocrinologia, 'Endocrinología').
nombre_visible(neurologia, 'Neurología').
nombre_visible(gastroenterologia, 'Gastroenterología').
nombre_visible(dermatologia, 'Dermatología').
nombre_visible(urologia, 'Urología').
nombre_visible(otorrinolaringologia, 'Otorrinolaringología').

nombre_visible(fiebre, 'Fiebre').
nombre_visible(tos, 'Tos').
nombre_visible(dolor_cabeza, 'Dolor de cabeza').
nombre_visible(malestar_general, 'Malestar general').
nombre_visible(perdida_olfato, 'Pérdida de olfato').
nombre_visible(dificultad_respiratoria, 'Dificultad respiratoria').
nombre_visible(dolor_pecho, 'Dolor de pecho').
nombre_visible(silbido_al_respirar, 'Silbido al respirar').
nombre_visible(mareo, 'Mareo').
nombre_visible(presion_alta, 'Presión alta').
nombre_visible(sed_excesiva, 'Sed excesiva').
nombre_visible(orina_frecuente, 'Orina frecuente').
nombre_visible(cansancio, 'Cansancio').
nombre_visible(perdida_peso, 'Pérdida de peso').
nombre_visible(nausea, 'Náusea').
nombre_visible(sensibilidad_luz, 'Sensibilidad a la luz').
nombre_visible(diarrea, 'Diarrea').
nombre_visible(vomito, 'Vómito').
nombre_visible(dolor_abdominal, 'Dolor abdominal').
nombre_visible(picazon, 'Picazón').
nombre_visible(enrojecimiento_piel, 'Enrojecimiento de la piel').
nombre_visible(descamacion, 'Descamación').
nombre_visible(ardor_al_orinar, 'Ardor al orinar').
nombre_visible(orina_turbia, 'Orina turbia').
nombre_visible(dolor_garganta, 'Dolor de garganta').
nombre_visible(dificultad_para_tragar, 'Dificultad para tragar').
nombre_visible(ganglios_inflamados, 'Ganglios inflamados').

% Criterios con su motivo: clasifican (basta uno) y explican (findall). Mismos umbrales que triaje.py.
criterio_rojo(S, _, _, _, _, 'Saturación de O2 < 90 % (hipoxemia grave)') :- S < 90.
criterio_rojo(_, P, _, _, _, 'Presión sistólica > 180 mmHg (crisis hipertensiva)') :- P > 180.
criterio_rojo(_, P, _, _, _, 'Presión sistólica < 90 mmHg (hipotensión)') :- P < 90.
criterio_rojo(_, _, T, _, _, 'Temperatura >= 40 °C (hiperpirexia)') :- T >= 40.
criterio_rojo(_, _, T, _, _, 'Temperatura < 35 °C (hipotermia)') :- T < 35.
criterio_rojo(_, _, _, FC, _, 'Frecuencia cardíaca > 130 lpm (taquicardia grave)') :- FC > 130.
criterio_rojo(_, _, _, FC, _, 'Frecuencia cardíaca < 40 lpm (bradicardia grave)') :- FC < 40.
criterio_rojo(_, _, _, _, FR, 'Frecuencia respiratoria > 30 rpm (taquipnea grave)') :- FR > 30.
criterio_rojo(_, _, _, _, FR, 'Frecuencia respiratoria < 8 rpm (bradipnea grave)') :- FR < 8.

% Los valores extremos ya los captura criterio_rojo/6.
criterio_amarillo(S, _, _, _, _, 'Saturación de O2 entre 90 y 94 % (hipoxemia moderada)') :- S >= 90, S =< 94.
criterio_amarillo(_, P, _, _, _, 'Presión sistólica entre 140 y 180 mmHg (presión elevada)') :- P >= 140, P =< 180.
criterio_amarillo(_, _, T, _, _, 'Temperatura >= 38 °C (fiebre)') :- T >= 38.
criterio_amarillo(_, _, _, FC, _, 'Frecuencia cardíaca > 100 lpm (taquicardia)') :- FC > 100.
criterio_amarillo(_, _, _, FC, _, 'Frecuencia cardíaca < 50 lpm (bradicardia)') :- FC < 50.
criterio_amarillo(_, _, _, _, FR, 'Frecuencia respiratoria > 20 rpm (taquipnea)') :- FR > 20.
criterio_amarillo(_, _, _, _, FR, 'Frecuencia respiratoria < 12 rpm (bradipnea)') :- FR < 12.

% Corte: un solo nivel, el más grave; N se asigna después del corte para que un nivel incorrecto falle.
nivel_base(S, P, T, FC, FR, N) :-
    criterio_rojo(S, P, T, FC, FR, _),
    !,
    N = 'Urgencia Roja'.

% Corte: un solo nivel, el más grave; N se asigna después del corte para que un nivel incorrecto falle.
nivel_base(S, P, T, FC, FR, N) :-
    criterio_amarillo(S, P, T, FC, FR, _),
    !,
    N = 'Urgencia Amarilla'.
nivel_base(_, _, _, _, _, 'Urgencia Verde').

% Nivel final = nivel por constantes vitales + ajuste por edad.
nivel_triaje(E, S, P, T, FC, FR, N) :-
    nivel_base(S, P, T, FC, FR, Base),
    nivel_ajustado_por_edad(E, T, Base, N).

% Adulto mayor (>= 65) o niño (< 5) con fiebre (>= 38 °C) sube un nivel.
ajuste_por_edad(E, T, 'Adulto mayor (>= 65 años) con fiebre (>= 38 °C): sube un nivel') :-
    E >= 65, T >= 38, !.
ajuste_por_edad(E, T, 'Niño menor de 5 años con fiebre (>= 38 °C): sube un nivel') :-
    E < 5, T >= 38.

% Roja es el máximo y se mantiene.
subir_nivel('Urgencia Verde', 'Urgencia Amarilla').
subir_nivel('Urgencia Amarilla', 'Urgencia Roja').
subir_nivel('Urgencia Roja', 'Urgencia Roja').

% Mismo patrón de corte que nivel_base/6.
nivel_ajustado_por_edad(E, T, Base, N) :-
    ajuste_por_edad(E, T, _),
    !,
    subir_nivel(Base, N).
nivel_ajustado_por_edad(_, _, Base, Base).

% Nivel, nivel base, motivos de ese nivel y ajuste por edad (o ninguno).
triaje_explicado(E, S, P, T, FC, FR, Nivel, Base, Motivos, Ajuste) :-
    nivel_base(S, P, T, FC, FR, Base),
    motivos_de_nivel(Base, S, P, T, FC, FR, Motivos),
    (   ajuste_por_edad(E, T, A)
    ->  Ajuste = A
    ;   Ajuste = ninguno
    ),
    nivel_ajustado_por_edad(E, T, Base, Nivel).

motivos_de_nivel('Urgencia Roja', S, P, T, FC, FR, Motivos) :-
    findall(M, criterio_rojo(S, P, T, FC, FR, M), Motivos).
motivos_de_nivel('Urgencia Amarilla', S, P, T, FC, FR, Motivos) :-
    findall(M, criterio_amarillo(S, P, T, FC, FR, M), Motivos).
motivos_de_nivel('Urgencia Verde', _, _, _, _, _, []).

% Enfermedades con al menos un síntoma del paciente (indeterminismo).
posible_diagnostico(ListaSintomasPaciente, Enfermedad) :-
    enfermedad_sintoma(Enfermedad, Sintoma),
    member(Sintoma, ListaSintomasPaciente).

% Porcentaje = round(100 * pesos presentes / pesos totales); se descarta bajo el umbral.
umbral_diagnostico(20).

diagnostico_probable(Sintomas, Enfermedad, Porcentaje) :-
    % setof: cada enfermedad una sola vez, aunque coincidan varios síntomas
    setof(E, posible_diagnostico(Sintomas, E), Enfermedades),
    member(Enfermedad, Enfermedades),
    peso_presente(Sintomas, Enfermedad, Puntaje),
    peso_total(Enfermedad, Total),
    Total > 0,
    Porcentaje is round(100 * Puntaje / Total),
    umbral_diagnostico(Umbral),
    Porcentaje >= Umbral.

% Agrega la prevalencia para desempatar.
diagnostico_ranking(Sintomas, Enfermedad, Porcentaje, Prevalencia) :-
    diagnostico_probable(Sintomas, Enfermedad, Porcentaje),
    prevalencia_de(Enfermedad, Prevalencia).

% Suma recursiva de una lista de pesos.
suma_pesos([], 0).
suma_pesos([Peso|Resto], Total) :-
    suma_pesos(Resto, TotalResto),
    Total is Peso + TotalResto.

% Pesos de los síntomas presentes y de todos los de la enfermedad.
peso_presente(Sintomas, Enfermedad, Puntaje) :-
    findall(Peso, (sintoma_peso(Enfermedad, Sintoma, Peso), member(Sintoma, Sintomas)), Pesos),
    suma_pesos(Pesos, Puntaje).

peso_total(Enfermedad, Total) :-
    findall(Peso, sintoma_peso(Enfermedad, _, Peso), Pesos),
    suma_pesos(Pesos, Total).

% Presentes y ausentes en listas paralelas: pyswip devuelve los pares Sintoma-Peso como texto.
explicacion_diagnostico(Sintomas, Enfermedad, Puntos, Total, Porcentaje,
                        Presentes, PesosPresentes, Ausentes, PesosAusentes) :-
    % once: posible_diagnostico/2 tiene éxito una vez por síntoma coincidente
    once(posible_diagnostico(Sintomas, Enfermedad)),
    peso_presente(Sintomas, Enfermedad, Puntos),
    peso_total(Enfermedad, Total),
    Total > 0,
    Porcentaje is round(100 * Puntos / Total),
    findall(S, (sintoma_peso(Enfermedad, S, _), member(S, Sintomas)), Presentes),
    findall(P, (sintoma_peso(Enfermedad, S, P), member(S, Sintomas)), PesosPresentes),
    findall(S, (sintoma_peso(Enfermedad, S, _), \+ member(S, Sintomas)), Ausentes),
    findall(P, (sintoma_peso(Enfermedad, S, P), \+ member(S, Sintomas)), PesosAusentes).

% Síntomas que no están en ninguna enfermedad (negación por fallo).
sintoma_desconocido(Sintomas, S) :-
    member(S, Sintomas),
    \+ sintoma_peso(_, S, _).

% Coherencia de la base: lo que falta declarar.
enfermedad_sin_especialista(Enfermedad) :-
    enfermedad_sintoma(Enfermedad, _),
    \+ especialista_recomendado(Enfermedad, _).

enfermedad_sin_prevalencia(Enfermedad) :-
    enfermedad_sintoma(Enfermedad, _),
    \+ prevalencia(Enfermedad, _).

elemento_sin_nombre_visible(X) :-
    (   sintoma_peso(X, _, _)
    ;   sintoma_peso(_, X, _)
    ;   especialidad(X)
    ),
    \+ nombre_visible(X, _).
