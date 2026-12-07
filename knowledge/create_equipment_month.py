"""Build the January cycle from reviewed source IDs and explicit coaching choices."""
import copy
import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / 'data.json').read_text())
catalog = {x['id']:x for x in json.loads((ROOT/'knowledge/modules/exercises.json').read_text())}

def ex(name, video, source, gear, fallback, fallback_reps):
    assert source in catalog, source
    return {'n':name,'v':video,'gif':None,'tip':'','sourceId':source,
            'gear':gear,'fallback':[fallback,fallback_reps]}

exercises = {
 'kbGoblet':ex('Гоблет-присед · гиря 16 кг','2iIKil6wK1E','free:Goblet_Squat','kettlebell','squat','3 × 15–20'),
 'kbDeadlift':ex('Становая тяга · одна гиря','9eVB3V3YFcg','wger:1003','kettlebell','bridge1','3 × 8–10 на ногу'),
 'kbRow':ex('Тяга гири одной рукой','21pQ0lN-LiI','free:One-Arm_Kettlebell_Row','kettlebell','ytw','3 круга по 8–10'),
 'kbReverse':ex('Обратные выпады · одна гиря','yWyMpfvd7Vo','wger:1734','kettlebell','rlunge','3 × 10–12 на ногу'),
 'kbSumo':ex('Становая тяга сумо · одна гиря','FpeXq8U6KdA','wger:1612','kettlebell','singlethrust','3 × 8–10 на ногу'),
 'bandApart':ex('Разведение ленты перед собой','Jcn93rBhUps','free:Band_Pull_Apart','bands','ytw','2 круга по 8–10'),
 'bandPress':ex('Жим ленты стоя','9JW83TriIs8','free:Shoulder_Press_-_With_Bands','bands','pike','2 × 6–10'),
 'bandLateral':ex('Подъём рук в стороны с лентой','wjqppYuWqMI','free:Lateral_Raise_-_With_Bands','bands','ytw','2 круга по 8–10'),
 'bandRow':ex('Тяга ленты сидя · без внешнего крепления','Hsxv_JPf9LQ','wger:2635','bands','kbRow','3 × 8–12 на руку'),
 'jackknife':ex('Складка · подъём корпуса и ног','y_DkMlSAlMA','free:Jackknife_Sit-Up','bodyweight','climber','3 × 12–16 на ногу'),
}

templates = {
 'A':{
  'label':'A · присед, спина и корпус',
  'list':[['kbGoblet','3 × 8–12'],['kbRow','3 × 8–12 на руку'],['side','2 × 30–45 сек на сторону'],['kbDeadlift','3 × 10–15'],['bandApart','2 × 12–20'],['jackknife','3 × 8–12']],
  'stretch':'legs', 'focus':'Присед и тяга на спину — основные упражнения для сравнения результатов.'},
 'B':{
  'label':'B · одна нога, ленты и плечи',
  'list':[['lunge','3 × 8–12 на ногу'],['bandPress','2 × 10–15'],['archhold','2 × 25–30 сек'],['bridge1','3 × 8–10 на ногу'],['bandRow','3 × 12–20'],['climber','3 × 12–16 на ногу']],
  'stretch':'upper', 'focus':'Болгарские пока с весом тела. Мост — в твоём рабочем диапазоне 8–10, без требования сразу делать 15–20.'},
 'C':{
  'label':'C · выпады, задняя цепь и плечи',
  'list':[['kbReverse','3 × 8–10 на ногу'],['pike','2 × 6–10'],['hollow','2 × 20–30 сек'],['kbSumo','3 × 10–15'],['bandLateral','2 × 12–20'],['singlethrust','3 × 8–10 на ногу']],
  'stretch':'full', 'focus':'Разный характер нагрузки; удержание корпуса стоит между упражнениями на повторения.'},
}

morning = [
 {'id':'IYtubDQenJk','name':'Энергичная зарядка · 15 мин'},
 {'id':'jTtBY4syEYs','name':'Зарядка · 10 мин'},
 {'id':'qP3qobZJZQI','name':'Активная зарядка · 12 мин'},
 {'id':'TkCQ0f8bd-g','name':'Зарядка · 10 мин, энергия'},
 {'id':'x1glJKJOVIU','name':'Зарядка · ATLETIZM'},
 {'id':'2W_utOaVQtw','name':'Иван Красавин · зарядка для спины · 14 мин'},
 {'id':'C2TDRZW6ai4','name':'Павел Зенюк · зарядка стоя · 15 мин'},
]
warmups=['9eydA0oKJa0','Y8Vl5plOQDY','4AJhkNwU_38','_6-k5-w1bZw','iB0dJwAWdtQ','0UaaTVKpd2g','cmple9fw65w']
stretches={
 'legs':['RsNsIiNa6rY','Ноги · 5 минут'],
 'upper':['0ZkuKwjyWtI','Верх тела · 5 минут'],
 'full':['QF7pYMrGeCY','Всё тело · 5 минут'],
 'peto':['HtJv4Gv5HTQ','Tom Peto · всё тело · 5 минут']}

start=dt.date(2027,1,9)
sessions={}
training_count=0
for day in range(31):
    date=start+dt.timedelta(days=day)
    week=min(day//7+1,5)
    slot=day%7
    session={'equipmentCycle':True,'cycleWeek':week,'morningIndex':day%7}
    if slot in [0,2,4]:
        letter={0:'A',2:'B',4:'C'}[slot]
        session.update(copy.deepcopy(templates[letter]))
        session.update(kind='S',template=letter,warmupId=warmups[training_count%len(warmups)])
        session['stretch']=['legs','upper','full','peto'][training_count%4]
        if training_count==0:
            session['list']=[[key,reps.replace('3 ×','2 ×',1) if key in ['kbGoblet','kbRow','kbDeadlift','jackknife'] else reps] for key,reps in session['list']]
            session['phaseNote']='Первая проба: у новых движений по два рабочих подхода. Выбирай выполнимый объём; это знакомство с инвентарём, не проверка максимума.'
        elif week==1:
            session['phaseNote']='Знакомство с инвентарём: начни с нижней границы повторений. Для новой ленты подбери сопротивление, с которым остаётся 2–3 повтора в запасе.'
        elif week==2:
            session['phaseNote']='Повтори прежнее сопротивление. Если все подходы прошлого раза были уверенными, добавь по одному повторению в пределах диапазона; иначе сохрани результат.'
        elif week==3:
            session['phaseNote']='Продолжай прибавлять повторы до верхней границы. Только после уверенного выполнения всех подходов можно выбрать более тугую ленту и вернуться к нижней границе. Гиря остаётся 16 кг.'
        elif week==4:
            session['phaseNote']='Закрепи лучший контролируемый результат. Рост повторений не обязателен. Если накопилась усталость, убери один подход; не пытайся одновременно увеличить всё.'
        else:
            session['phaseNote']='Сравни с первым выполнением этого комплекса: повторы, выбранная лента и запас сил. Без максимальных тестов и обязательного прибавления.'
        training_count+=1
    elif slot in [1,5]:
        easy=slot==1
        session.update(kind='K',easy=easy,minutes=25 if easy else (20 if week==1 else 24),warmupId=warmups[training_count%len(warmups)],stretch=['full','peto'][week%2])
    else:
        session.update(kind='R',text='Зарядка остаётся. День без основной тренировки; ходьба по желанию и самочувствию, без добивания колец.')
    if day==30:
        session['review']='Подведи итоги месяца: замер талии в привычных условиях и результаты основных упражнений. Вес не нужен.'
    sessions[date.isoformat()]=session

program={
 'id':'equipment2027','title':'Гиря + ленты · месяц','start':'2027-01-09','end':'2027-02-08',
 'equipment':{'kettlebell':{'quantity':1,'kg':16,'status':'expected'},'bands':{'type':'long_closed_loops','levels':['light','medium'],'status':'expected'},'support':'stable_stool','external_anchor_required':False},
 'summary':'3 силовые A/B/C + 2 кардио + 2 восстановления за 7 дней. Каждый день зарядка. Удержания перемешаны с повторениями.',
 'coachingParameters':{'evidence':'Тренерская адаптация, а не дословный протокол исследования','rir':'2–3','restCompoundSeconds':[90,120],'restAccessorySeconds':[60,90],'durationMinutes':[45,65], 'pushups':'До 100 за день суммарно, привычными подходами. Счётчик сохранён; учитывай жим ленты и пайк, не добирай через боль или выраженную усталость.'},
 'progressionSourceIds':['progress_reps_or_load','progression_variables'],
 'sources':[{'id':'progress_reps_or_load','url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC9528903/','scope':'Исследование нагрузки/повторений в упражнениях с отягощениями для ног; перенос на домашний план — тренерская адаптация.'},{'id':'progression_variables','url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC6616272/','scope':'Технический отчёт/мнение; не официальный стандарт ACSM.'}],
 'equipmentNote':'Гиря и ленты пока ожидаются. Начинай этот вариант после их появления. Для каждого нового упражнения предусмотрена замена; Y-T-W временно не равноценная по сопротивлению замена тяге.',
 'exercises':exercises,'morning':morning,'stretches':stretches,'sessions':sessions,
}
checks_path=ROOT/'knowledge/month_video_checks.json'
if checks_path.exists():
    checks={x['id']:x for x in json.loads(checks_path.read_text())}
    used={x['v'] for x in exercises.values()}|{x['id'] for x in morning}|{x[0] for x in stretches.values()}|{x['warmupId'] for x in sessions.values() if 'warmupId' in x}
    if all(checks.get(i,{}).get('status')=='available' for i in used):
        program['videoVerification']={i:checks[i] for i in sorted(used)}
        program['videoVerificationScope']='Доступность, автор и название проверены через YouTube oEmbed; это не визуальный просмотр роликов и не проверка техники пользователя.'
data.setdefault('programs',{})['equipment2027']=program
(ROOT/'data.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
(ROOT/'knowledge/equipment_month_2027.json').write_text(json.dumps(program,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'days':len(sessions),'strength':sum(s['kind']=='S' for s in sessions.values()),'cardio':sum(s['kind']=='K' for s in sessions.values()),'recovery':sum(s['kind']=='R' for s in sessions.values()),'kettlebell_exercises':sum(x['gear']=='kettlebell' for x in exercises.values()),'band_exercises':sum(x['gear']=='bands' for x in exercises.values()),'all_unique_workout_exercises':len({x[0] for s in sessions.values() for x in s.get('list',[])})},ensure_ascii=False))
