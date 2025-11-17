from neo4j import GraphDatabase

driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'password'))
session = driver.session()
result = session.run('MATCH (n:EEE_F111:Materials) DETACH DELETE n RETURN count(n) as deleted')
deleted = result.single()['deleted']
print(f'✅ Deleted {deleted} Materials nodes')
session.close()
driver.close()
print('\n🚀 Now run: python main.py')

